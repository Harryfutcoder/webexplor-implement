from __future__ import annotations

from collections import defaultdict, deque

from .policy import CuriosityModel
from .types import Action, Transition


class DFA:
    """On-the-fly deterministic finite automaton used for high-level guidance."""

    def __init__(self) -> None:
        self.root_state: str | None = None
        self.transitions: dict[tuple[str, str], str] = {}
        self._actions: dict[tuple[str, str], Action] = {}
        self._adjacency: dict[str, list[tuple[str, str]]] = defaultdict(list)

    def set_root(self, state_id: str) -> None:
        if self.root_state is None:
            self.root_state = state_id

    def add_transition(self, source: str, action: Action, target: str) -> None:
        self.transitions[(source, action.id)] = target
        self._actions[(source, action.id)] = action
        self._rebuild_adjacency()

    def select_trace(self, curiosity: CuriosityModel) -> list[Action]:
        if self.root_state is None or not self.transitions:
            return []

        target_transition = max(
            (
                Transition(source=source, action=action_id, target=target)
                for (source, action_id), target in self.transitions.items()
            ),
            key=curiosity.curiosity,
        )
        prefix = self.shortest_trace_to(target_transition.source)
        target_action = self._actions[
            (target_transition.source, target_transition.action)
        ]
        return [*prefix, target_action]

    def shortest_trace_to(self, target_state: str) -> list[Action]:
        if self.root_state is None:
            return []
        if self.root_state == target_state:
            return []

        queue: deque[tuple[str, list[tuple[str, str]]]] = deque()
        queue.append((self.root_state, []))
        visited = {self.root_state}

        while queue:
            state, path = queue.popleft()
            for next_state, action_id in self._adjacency.get(state, []):
                if next_state in visited:
                    continue
                next_path = [*path, (state, action_id)]
                if next_state == target_state:
                    return [self._actions[key] for key in next_path]
                visited.add(next_state)
                queue.append((next_state, next_path))
        return []

    def _rebuild_adjacency(self) -> None:
        adjacency: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for (source, action_id), target in self.transitions.items():
            adjacency[source].append((target, action_id))
        self._adjacency = adjacency
