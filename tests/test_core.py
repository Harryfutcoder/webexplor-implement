from webexplor.core import WebExplor, WebExplorConfig
from webexplor.envs import ToyWebEnvironment


def test_webexplor_discovers_deep_toy_path() -> None:
    explorer = WebExplor(
        ToyWebEnvironment(),
        WebExplorConfig(
            max_total_steps=220,
            max_steps_per_episode=30,
            stuck_after_steps=20,
            random_seed=7,
        ),
    )

    result = explorer.run()

    transitions = set(result.dfa.transitions.items()) if result.dfa else set()
    assert result.states_seen >= 5
    assert (("s1", "click:submit:owner"), "s2") in transitions
    assert any(action == "click:delete:owner" for (_, action), _ in transitions)
    assert result.failures
