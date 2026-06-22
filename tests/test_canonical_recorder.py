import json

from webexplor.canonical_recorder import (
    CanonicalMainTableRecorder,
    canonical_action_signature,
)
from webexplor.core import WebExplor, WebExplorConfig
from webexplor.envs import ToyWebEnvironment
from webexplor.types import Action


def test_recorder_writes_newest_and_finish_json(tmp_path) -> None:
    recorder = CanonicalMainTableRecorder(
        site="toy-demo",
        algorithm="webexplor",
        seed="seedtest",
        profile="toy",
        run_dir=tmp_path,
    )
    explorer = WebExplor(
        ToyWebEnvironment(),
        WebExplorConfig(max_total_steps=80, random_seed=7, stuck_after_steps=15),
        recorder=recorder,
    )

    explorer.run()

    newest_path = tmp_path / "output_data" / "newest.json"
    finish_files = list((tmp_path / "output_data").glob("*-finish.json"))
    data = json.loads(newest_path.read_text(encoding="utf-8"))

    assert newest_path.exists()
    assert finish_files
    assert data["canonical_metric_source"]["algorithm"] == "webexplor"
    assert data["canonical_summary"]["unique_states"] == len(data["state_list"])
    assert data["canonical_summary"]["unique_actions"] == sum(
        1
        for action_repr, count in data["action_list"]
        if int(count or 0) > 0 and not str(action_repr).startswith("RestartAction(")
    )
    assert len(data["transition_list"]) == 80
    assert any(int(count) > 0 for _, count in data["action_list"])
    assert data["last_observation"]["phase"] == "after_action"


def test_recorder_does_not_change_native_algorithm_result(tmp_path) -> None:
    config = WebExplorConfig(
        max_total_steps=120,
        max_steps_per_episode=30,
        stuck_after_steps=20,
        random_seed=7,
    )
    native_result = WebExplor(ToyWebEnvironment(), config).run()

    recorder = CanonicalMainTableRecorder(
        site="toy-demo",
        algorithm="webexplor",
        seed="seed7",
        profile="toy",
        run_dir=tmp_path,
    )
    recorded_result = WebExplor(ToyWebEnvironment(), config, recorder=recorder).run()

    assert recorded_result.states_seen == native_result.states_seen
    assert recorded_result.transitions_seen == native_result.transitions_seen
    assert len(recorded_result.failures) == len(native_result.failures)


def test_qexplore_style_action_string_maps_to_canonical_signature() -> None:
    signature = canonical_action_signature(
        "tag=a name=owners href=/owners text=Owners action=click"
    )

    assert signature.startswith("ClickAction(")
    assert "qexplore://a/owners" in signature
    assert "redirect" in signature


def test_native_action_maps_to_webtest_input_signature() -> None:
    action = Action(
        id="input:email",
        kind="input",
        target="email",
        attrs=(("name", "email"), ("type", "email")),
    )

    assert canonical_action_signature(action).startswith("RandomInputAction(")
