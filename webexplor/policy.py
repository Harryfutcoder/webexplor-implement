from __future__ import annotations

import math
import random
from collections import defaultdict

from .types import Action, Transition


class CuriosityModel:
    """MBIE-EB style transition curiosity from the paper."""

    def __init__(self) -> None:
        self._counts: defaultdict[Transition, int] = defaultdict(lambda: 1)

    def reward(self, transition: Transition) -> float:
        return self.curiosity(transition)

    def curiosity(self, transition: Transition) -> float:
        return 1.0 / math.sqrt(self._counts[transition])

    def record(self, transition: Transition) -> None:
        self._counts[transition] += 1

    def count(self, transition: Transition) -> int:
        return self._counts[transition]


class QLearningPolicy:
    """Q-learning policy with Gumbel action selection."""

    def __init__(
        self,
        discount: float = 0.95,
        temperature: float = 1.0,
        rng: random.Random | None = None,
    ) -> None:
        self.discount = discount
        self.temperature = temperature
        self.rng = rng or random.Random()
        self.q: defaultdict[tuple[str, str], float] = defaultdict(float)
        self.valid_actions: dict[str, dict[str, Action]] = {}

    def set_valid_actions(self, state_id: str, actions: tuple[Action, ...]) -> None:
        self.valid_actions[state_id] = {action.id: action for action in actions}

    def select_action(self, state_id: str) -> Action | None:
        actions = list(self.valid_actions.get(state_id, {}).values())
        if not actions:
            return None
        if len(actions) == 1:
            return actions[0]

        def score(action: Action) -> float:
            value = self.q[(state_id, action.id)]
            return (value + self._gumbel()) / max(self.temperature, 1e-9)

        return max(actions, key=score)

    def update(
        self,
        source_state: str,
        action_id: str,
        reward: float,
        target_state: str,
    ) -> None:
        next_actions = self.valid_actions.get(target_state, {})
        next_q = 0.0
        if next_actions:
            next_q = max(self.q[(target_state, action)] for action in next_actions)
        self.q[(source_state, action_id)] = reward + self.discount * next_q

    def _gumbel(self) -> float:
        u = min(max(self.rng.random(), 1e-12), 1.0 - 1e-12)
        return -math.log(-math.log(u))
