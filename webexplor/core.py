from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Protocol

from .canonical_recorder import CanonicalMainTableRecorder
from .dfa import DFA
from .policy import CuriosityModel, QLearningPolicy
from .preprocess import StateRegistry
from .types import Action, FailedTest, Page, StepResult, Transition


class WebEnvironment(Protocol):
    """Minimal environment interface needed by WebExplor."""

    def reset(self) -> Page:
        ...

    def step(self, action: Action) -> StepResult:
        ...


@dataclass(frozen=True)
class WebExplorConfig:
    max_steps_per_episode: int = 30
    max_total_steps: int = 300
    stuck_after_steps: int = 40
    similarity_threshold: float = 0.8
    discount: float = 0.95
    temperature: float = 1.0
    time_budget_seconds: float | None = None
    random_seed: int | None = None


@dataclass
class RunResult:
    total_steps: int
    episodes: int
    states_seen: int
    transitions_seen: int
    failures: list[FailedTest] = field(default_factory=list)
    dfa: DFA | None = None
    policy: QLearningPolicy | None = None
    curiosity: CuriosityModel | None = None


class WebExplor:
    """Algorithm 1 from the paper in compact executable form."""

    def __init__(
        self,
        env: WebEnvironment,
        config: WebExplorConfig | None = None,
        recorder: CanonicalMainTableRecorder | None = None,
    ) -> None:
        self.env = env
        self.config = config or WebExplorConfig()
        self.recorder = recorder
        self.rng = random.Random(self.config.random_seed)
        self.registry = StateRegistry(self.config.similarity_threshold)
        self.policy = QLearningPolicy(
            discount=self.config.discount,
            temperature=self.config.temperature,
            rng=self.rng,
        )
        self.curiosity = CuriosityModel()
        self.dfa = DFA()

    def run(self) -> RunResult:
        failures: list[FailedTest] = []
        total_steps = 0
        episodes = 0
        no_new_state_steps = 0
        deadline = self._deadline()

        while total_steps < self.config.max_total_steps and not self._expired(deadline):
            page = self.env.reset()
            current = self.registry.abstract_page(page)
            state = current.state
            self.dfa.set_root(state.id)
            self.policy.set_valid_actions(state.id, current.actions)
            if self.recorder is not None:
                self.recorder.on_initial_state(page.url, current.actions)
            trace = [state.id]
            forced_trace: list[Action] = []
            episodes += 1

            for _ in range(self.config.max_steps_per_episode):
                if total_steps >= self.config.max_total_steps or self._expired(deadline):
                    break

                if (
                    no_new_state_steps >= self.config.stuck_after_steps
                    and self.dfa.transitions
                    and not forced_trace
                ):
                    selected = self.dfa.select_trace(self.curiosity)
                    if selected:
                        page = self.env.reset()
                        current = self.registry.abstract_page(page)
                        state = current.state
                        self.policy.set_valid_actions(state.id, current.actions)
                        if self.recorder is not None:
                            self.recorder.on_initial_state(page.url, current.actions)
                        trace = [state.id]
                        forced_trace = selected
                        no_new_state_steps = 0

                action = self._next_action(state.id, forced_trace)
                if action is None:
                    break

                previous_state = state
                previous_url = page.url
                previous_actions = current.actions
                if self.recorder is not None:
                    self.recorder.on_before_action(
                        current_url=previous_url,
                        visible_actions=previous_actions,
                        selected_action=action,
                    )
                result = self.env.step(action)
                current = self.registry.abstract_page(result.page)
                state = current.state
                self.policy.set_valid_actions(state.id, current.actions)
                if self.recorder is not None:
                    self.recorder.on_after_action(
                        previous_url=previous_url,
                        previous_visible_actions=previous_actions,
                        selected_action=action,
                        current_url=result.page.url,
                        visible_actions=current.actions,
                    )

                transition = Transition(previous_state.id, action.id, state.id)
                reward = self.curiosity.reward(transition)
                self.policy.update(previous_state.id, action.id, reward, state.id)
                self.curiosity.record(transition)
                self.dfa.add_transition(previous_state.id, action, state.id)

                trace.extend([action.id, state.id])
                total_steps += 1
                no_new_state_steps = 0 if current.is_new_state else no_new_state_steps + 1

                if result.failed:
                    failures.append(
                        FailedTest(
                            trace=tuple(trace),
                            message=result.failure_message or "unknown failure",
                        )
                    )
                page = result.page

        if self.recorder is not None:
            self.recorder.finalize(status="finish")

        return RunResult(
            total_steps=total_steps,
            episodes=episodes,
            states_seen=len(self.registry.states),
            transitions_seen=len(self.dfa.transitions),
            failures=failures,
            dfa=self.dfa,
            policy=self.policy,
            curiosity=self.curiosity,
        )

    def _deadline(self) -> float | None:
        if self.config.time_budget_seconds is None:
            return None
        return time.monotonic() + self.config.time_budget_seconds

    def _next_action(self, state_id: str, forced_trace: list[Action]) -> Action | None:
        if forced_trace:
            action = forced_trace.pop(0)
            current_actions = self.policy.valid_actions.get(state_id, {})
            if action.id in current_actions:
                return current_actions[action.id]
            forced_trace.clear()
        return self.policy.select_action(state_id)

    @staticmethod
    def _expired(deadline: float | None) -> bool:
        return deadline is not None and time.monotonic() >= deadline
