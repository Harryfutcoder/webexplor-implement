from webexplor.dfa import DFA
from webexplor.policy import CuriosityModel
from webexplor.types import Action, Transition


def test_dfa_selects_shortest_trace_to_most_curious_transition() -> None:
    dfa = DFA()
    curiosity = CuriosityModel()
    action_a = Action(id="click:a", kind="click", target="a")
    action_b = Action(id="click:b", kind="click", target="b")

    dfa.set_root("s0")
    dfa.add_transition("s0", action_a, "s1")
    dfa.add_transition("s1", action_b, "s2")

    for _ in range(4):
        curiosity.record(Transition("s0", "click:a", "s1"))

    selected = dfa.select_trace(curiosity)

    assert [action.id for action in selected] == ["click:a", "click:b"]
