from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from webexplor import CanonicalMainTableRecorder, ToyWebEnvironment, WebExplor, WebExplorConfig


DEFAULT_SEEDS = ["seed1", "seed2", "seed3", "seed4", "seed5"]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run portable 5-seed WebExplor experiments on bundled environments."
    )
    parser.add_argument(
        "--site",
        default="toy-demo",
        choices=["toy-demo"],
        help="bundled environment to run; real browser sites require a custom WebEnvironment adapter",
    )
    parser.add_argument("--seeds", default=",".join(DEFAULT_SEEDS))
    parser.add_argument("--steps", type=int, default=220)
    parser.add_argument("--max-steps-per-episode", type=int, default=30)
    parser.add_argument("--stuck-after-steps", type=int, default=20)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("webtest_output") / "result",
        help="result root compatible with WebTest output layout",
    )
    parser.add_argument(
        "--summary-csv",
        type=Path,
        default=Path("webtest_output") / "summary_5seed.csv",
    )
    args = parser.parse_args()

    seeds = [seed.strip() for seed in args.seeds.split(",") if seed.strip()]
    if not seeds:
        raise SystemExit("No seeds provided.")

    rows = []
    for seed in seeds:
        seed_number = _seed_number(seed)
        run_dir = args.out / f"{args.site}-webexplor-1agent-webexplor-{seed}"
        recorder = CanonicalMainTableRecorder(
            site=args.site,
            algorithm="webexplor",
            seed=seed,
            profile="webexplor-1agent",
            run_dir=run_dir,
        )
        explorer = WebExplor(
            ToyWebEnvironment(),
            WebExplorConfig(
                max_total_steps=args.steps,
                max_steps_per_episode=args.max_steps_per_episode,
                stuck_after_steps=args.stuck_after_steps,
                random_seed=seed_number,
            ),
            recorder=recorder,
        )
        result = explorer.run()
        metrics = _load_metrics(run_dir)
        row = {
            "site": args.site,
            "algorithm": "webexplor",
            "seed": seed,
            "run_dir": str(run_dir),
            "native_states": result.states_seen,
            "native_transitions": result.transitions_seen,
            "failures": len(result.failures),
            **metrics,
        }
        rows.append(row)
        print(
            "[run] {seed}: states={unique_states} actions={unique_actions} "
            "interactions={total_interactions} failures={failures}".format(**row),
            flush=True,
        )

    _write_summary(args.summary_csv, rows)
    _print_aggregate(rows)
    return 0


def _seed_number(seed: str) -> int:
    digits = "".join(char for char in seed if char.isdigit())
    if digits:
        return int(digits)
    return abs(hash(seed)) % 1_000_000


def _load_metrics(run_dir: Path) -> dict[str, int]:
    data = json.loads((run_dir / "output_data" / "newest.json").read_text(encoding="utf-8"))
    actions = data.get("action_list", [])
    transitions = [tuple(item) for item in data.get("transition_list", [])]

    unique_actions = 0
    for item in actions:
        try:
            action_repr, count = item[0], int(item[1] or 0)
        except Exception:
            continue
        if count > 0 and not str(action_repr).startswith("RestartAction("):
            unique_actions += 1

    return {
        "unique_states": len(data.get("state_list", [])),
        "unique_actions": unique_actions,
        "total_interactions": len(transitions),
        "unique_transition_edges": len(set(transitions)),
        "unique_urls": len(data.get("url_count", {})),
    }


def _write_summary(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "site",
        "algorithm",
        "seed",
        "unique_states",
        "unique_actions",
        "total_interactions",
        "unique_transition_edges",
        "unique_urls",
        "native_states",
        "native_transitions",
        "failures",
        "run_dir",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"[summary] wrote {path}")


def _print_aggregate(rows: list[dict[str, object]]) -> None:
    states = [int(row["unique_states"]) for row in rows]
    actions = [int(row["unique_actions"]) for row in rows]
    print("[aggregate]")
    print(f"  unique_states_mean={statistics.fmean(states):.2f}")
    print(f"  unique_actions_mean={statistics.fmean(actions):.2f}")
    if len(rows) > 1:
        print(f"  unique_states_sd={statistics.stdev(states):.2f}")
        print(f"  unique_actions_sd={statistics.stdev(actions):.2f}")


if __name__ == "__main__":
    raise SystemExit(main())
