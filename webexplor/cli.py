from __future__ import annotations

import argparse
from pathlib import Path

from .canonical_recorder import CanonicalMainTableRecorder
from .core import WebExplor, WebExplorConfig
from .envs import ToyWebEnvironment


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the WebExplor toy demo.")
    parser.add_argument("--demo", action="store_true", help="run the toy environment")
    parser.add_argument("--steps", type=int, default=160, help="maximum total steps")
    parser.add_argument("--seed", type=int, default=7, help="random seed")
    parser.add_argument(
        "--stuck-after",
        type=int,
        default=25,
        help="steps without a new state before DFA trace guidance is used",
    )
    parser.add_argument(
        "--canonical-run-dir",
        type=Path,
        default=None,
        help="run directory for WebTest-compatible canonical metrics",
    )
    parser.add_argument(
        "--no-canonical-recorder",
        action="store_true",
        help="disable canonical metric output for the demo",
    )
    args = parser.parse_args(argv)

    if not args.demo:
        parser.error("only --demo is implemented in this compact reproduction")

    recorder = None
    if not args.no_canonical_recorder:
        run_dir = args.canonical_run_dir or Path(
            "webtest_output"
        ) / "result" / f"toy-demo-webexplor-seed{args.seed}"
        recorder = CanonicalMainTableRecorder(
            site="toy-demo",
            algorithm="webexplor",
            seed=f"seed{args.seed}",
            profile="toy-demo",
            run_dir=run_dir,
        )

    explorer = WebExplor(
        ToyWebEnvironment(),
        WebExplorConfig(
            max_total_steps=args.steps,
            stuck_after_steps=args.stuck_after,
            random_seed=args.seed,
        ),
        recorder=recorder,
    )
    result = explorer.run()

    print("WebExplor demo summary")
    print(f"  episodes: {result.episodes}")
    print(f"  total steps: {result.total_steps}")
    print(f"  states discovered: {result.states_seen}")
    print(f"  DFA transitions: {result.transitions_seen}")
    print(f"  failures: {len(result.failures)}")
    if recorder is not None:
        print(f"  canonical metrics: {recorder.output_dir / 'newest.json'}")

    if result.dfa is not None:
        print("\nDFA transitions")
        for (source, action), target in sorted(result.dfa.transitions.items()):
            print(f"  {source} --{action}--> {target}")

    if result.failures:
        print("\nFailure traces")
        for failure in result.failures[:3]:
            print(f"  {failure.message}")
            print(f"    {_format_trace(failure.trace)}")
        if len(result.failures) > 3:
            print(f"  ... {len(result.failures) - 3} more")

    return 0


def _format_trace(trace: tuple[str, ...], max_items: int = 22) -> str:
    if len(trace) <= max_items:
        return " -> ".join(trace)
    head = list(trace[:10])
    tail = list(trace[-8:])
    return " -> ".join([*head, "...", *tail])


if __name__ == "__main__":
    raise SystemExit(main())
