from __future__ import annotations

import json
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .types import Action


TRACKING_QUERY_NAMES = {"source", "return_to"}
AUTH_PATH_PARTS = {"/login", "/signup", "/password_reset"}


@dataclass
class CanonicalStateRecord:
    info: str
    action_ids: list[int]
    visited_time: int = 0
    detailed_data: dict[str, dict[str, int]] = field(default_factory=dict)

    def to_json(self) -> dict[str, object]:
        return {
            "info": self.info,
            "action_list": self.action_ids,
            "visited_time": self.visited_time,
            "detailed_data": self.detailed_data,
        }


class CanonicalMainTableRecorder:
    """WebTest-compatible side-channel recorder for main-table metrics.

    The recorder observes browser URLs, visible actions, and the native action
    that the baseline already selected. It never returns canonical IDs, counts,
    novelty, or graph information to the algorithm.
    """

    def __init__(
        self,
        site: str,
        algorithm: str,
        seed: str,
        run_dir: str | Path,
        profile: str = "default",
        note: str | None = None,
    ) -> None:
        self.site = site
        self.algorithm = algorithm
        self.seed = seed
        self.profile = profile
        self.run_dir = Path(run_dir)
        self.output_dir = self.run_dir / "output_data"
        self.note = (
            note
            or "External baseline policy preserved; WebTest-compatible accounting side channel."
        )

        self._action_ids: dict[str, int] = {}
        self._action_counts: Counter[str] = Counter()
        self._state_ids: dict[tuple[str, tuple[str, ...]], int] = {}
        self._state_records: list[CanonicalStateRecord] = []
        self._transition_records: list[tuple[int, int, int]] = []
        self._url_count: Counter[str] = Counter()
        self._last_observation: dict[str, object] | None = None

    def on_initial_state(
        self,
        current_url: str,
        visible_actions: Iterable[object],
    ) -> None:
        normalized_url = normalize_url_for_state(current_url)
        self._add_or_get_state(current_url, visible_actions, increment=True)
        self._url_count[normalized_url] += 1
        self._last_observation = {
            "phase": "initial",
            "current_url": current_url,
            "visible_actions": [
                canonical_action_signature(action) for action in visible_actions
            ],
        }
        self.save_newest_json()

    def on_before_action(
        self,
        current_url: str,
        visible_actions: Iterable[object],
        selected_action: object,
    ) -> None:
        visible_actions = tuple(visible_actions)
        self._add_or_get_state(current_url, visible_actions, increment=False)
        self._register_action(canonical_action_signature(selected_action))
        self._last_observation = {
            "phase": "before_action",
            "current_url": current_url,
            "visible_actions": [
                canonical_action_signature(action) for action in visible_actions
            ],
            "selected_action": canonical_action_signature(selected_action),
        }
        self.save_newest_json()

    def on_after_action(
        self,
        previous_url: str,
        previous_visible_actions: Iterable[object],
        selected_action: object,
        current_url: str,
        visible_actions: Iterable[object],
    ) -> None:
        previous_visible_actions = tuple(previous_visible_actions)
        visible_actions = tuple(visible_actions)
        source_actions = (*previous_visible_actions, selected_action)

        source_state_id = self._add_or_get_state(
            previous_url,
            source_actions,
            increment=True,
        )
        target_state_id = self._add_or_get_state(
            current_url,
            visible_actions,
            increment=True,
        )
        selected_action_repr = canonical_action_signature(selected_action)
        selected_action_id = self._register_action(selected_action_repr)

        self._action_counts[selected_action_repr] += 1
        detail_key = str(selected_action_id)
        previous_detail = self._state_records[source_state_id].detailed_data.get(
            detail_key,
            {"execution_time": 0, "child_state": target_state_id},
        )
        self._state_records[source_state_id].detailed_data[detail_key] = {
            "execution_time": int(previous_detail["execution_time"]) + 1,
            "child_state": target_state_id,
        }
        self._transition_records.append(
            (source_state_id, selected_action_id, target_state_id)
        )
        self._url_count[normalize_url_for_state(current_url)] += 1
        self._last_observation = {
            "phase": "after_action",
            "previous_url": previous_url,
            "previous_visible_actions": [
                canonical_action_signature(action) for action in previous_visible_actions
            ],
            "selected_action": selected_action_repr,
            "current_url": current_url,
            "visible_actions": [
                canonical_action_signature(action) for action in visible_actions
            ],
        }
        self.save_newest_json()

    def finalize(self, status: str = "finish") -> Path:
        self.save_newest_json()
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        finish_path = self.output_dir / f"{timestamp}-{status}.json"
        self._atomic_write_json(finish_path, self._snapshot())
        return finish_path

    def save_newest_json(self) -> Path:
        newest_path = self.output_dir / "newest.json"
        self._atomic_write_json(newest_path, self._snapshot())
        return newest_path

    def _add_or_get_state(
        self,
        url: str,
        actions: Iterable[object],
        increment: bool,
    ) -> int:
        normalized_url = normalize_url_for_state(url)
        action_reprs = tuple(
            sorted({canonical_action_signature(action) for action in actions})
        )
        key = (normalized_url, action_reprs)

        state_id = self._state_ids.get(key)
        if state_id is None:
            action_ids = [self._register_action(action_repr) for action_repr in action_reprs]
            state_id = len(self._state_records)
            self._state_ids[key] = state_id
            self._state_records.append(
                CanonicalStateRecord(
                    info=canonical_state_info(normalized_url, action_reprs),
                    action_ids=action_ids,
                )
            )
        else:
            for action_repr in action_reprs:
                self._register_action(action_repr)

        if increment:
            self._state_records[state_id].visited_time += 1
        return state_id

    def _register_action(self, action_repr: str) -> int:
        action_id = self._action_ids.get(action_repr)
        if action_id is None:
            action_id = len(self._action_ids)
            self._action_ids[action_repr] = action_id
            self._action_counts[action_repr] += 0
        return action_id

    def _snapshot(self) -> dict[str, object]:
        actions_by_id = sorted(self._action_ids.items(), key=lambda item: item[1])
        state_list = [record.to_json() for record in self._state_records]
        action_list = [
            [action_repr, int(self._action_counts[action_repr])]
            for action_repr, _ in actions_by_id
        ]
        transition_list = [list(item) for item in self._transition_records]
        url_count = dict(sorted(self._url_count.items()))

        return {
            "action_list": action_list,
            "state_list": state_list,
            "url_count": url_count,
            "transition_list": transition_list,
            "canonical_metric_source": {
                "schema_version": 1,
                "algorithm": self.algorithm,
                "site": self.site,
                "seed": self.seed,
                "profile": self.profile,
                "note": self.note,
            },
            "canonical_summary": {
                "unique_states": len(state_list),
                "unique_actions": sum(
                    1
                    for action_repr, count in action_list
                    if int(count or 0) > 0 and not is_control_restart(str(action_repr))
                ),
                "total_interactions": len(transition_list),
                "unique_transition_edges": len(
                    {tuple(item) for item in transition_list}
                ),
                "unique_urls": len(url_count),
            },
            "last_observation": self._last_observation,
        }

    def _atomic_write_json(self, path: Path, payload: dict[str, object]) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_name(f"{path.name}.tmp")
        tmp_path.write_text(
            json.dumps(payload, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        tmp_path.replace(path)


def canonical_state_info(url: str, action_reprs: tuple[str, ...]) -> str:
    actions = ", ".join(action_reprs)
    return f"ActionSetWithExecutionTimesState(actions=[{actions}], url={url!r})"


def canonical_action_signature(native_action: object) -> str:
    if isinstance(native_action, Action):
        return _signature_from_webexplor_action(native_action)
    return _signature_from_external_action(str(native_action))


def normalize_url_for_state(raw_url: str) -> str:
    preserve_hash = os.environ.get("WEBTEST_URL_PRESERVE_HASH_ROUTE") == "1"
    parsed = urlsplit(raw_url)
    path = parsed.path or "/"
    query = "" if _is_auth_path(path) else _normalized_query(parsed.query)
    fragment = parsed.fragment if preserve_hash else ""
    return urlunsplit((parsed.scheme, parsed.netloc, path, query, fragment))


def is_control_restart(action_repr: str) -> bool:
    return action_repr.startswith("RestartAction(")


def _signature_from_webexplor_action(action: Action) -> str:
    attrs = dict(action.attrs)
    locator = _native_locator(action, attrs)
    location = action.target
    text = action.text or attrs.get("aria-label") or attrs.get("title") or attrs.get("value") or ""

    if action.kind == "input":
        return _call_repr("RandomInputAction", locator, location, text)
    if action.kind == "select":
        return _call_repr("RandomSelectAction", locator, location, text)

    action_type = _click_action_type(action, attrs)
    addition_info = attrs.get("href") or attrs.get("formaction") or attrs.get("data-action") or ""
    return _call_repr(
        "ClickAction",
        locator,
        location,
        text,
        action_type,
        addition_info,
    )


def _signature_from_external_action(action_text: str) -> str:
    stripped = action_text.strip()
    if stripped.startswith(
        ("ClickAction(", "RandomInputAction(", "RandomSelectAction(", "RestartAction(")
    ):
        return stripped
    if "restart" in stripped.lower():
        return _call_repr("RestartAction", _field_value(stripped, "url") or stripped)

    lowered = stripped.lower()
    fields = _parse_action_fields(stripped)
    tag = fields.get("tag") or fields.get("tagname") or _tag_from_markup(stripped)
    tag = (tag or "unknown").lower()
    name = fields.get("name") or fields.get("id") or fields.get("data-action") or ""
    value = fields.get("value") or fields.get("text") or ""
    href = fields.get("href") or ""
    action_type_hint = fields.get("type") or fields.get("action") or ""
    locator = f"qexplore://{tag}/{name}|{value}|{href}"
    location = fields.get("xpath") or fields.get("locator") or locator
    text = fields.get("text") or value

    if tag == "select" or "select" in lowered:
        return _call_repr("RandomSelectAction", locator, location, text)
    if tag in {"input", "textarea"} and action_type_hint.lower() not in {
        "button",
        "submit",
        "reset",
        "checkbox",
        "radio",
    }:
        return _call_repr("RandomInputAction", locator, location, text)

    action_type = "redirect" if tag in {"a", "link"} or href else "click"
    if "submit" in action_type_hint.lower() or "submit" in lowered:
        action_type = "submit"
    return _call_repr("ClickAction", locator, location, text, action_type, href)


def _native_locator(action: Action, attrs: dict[str, str]) -> str:
    if attrs.get("xpath"):
        return attrs["xpath"]
    if attrs.get("id"):
        return f"css=#{attrs['id']}"
    if attrs.get("name"):
        return f"css=[name={attrs['name']!r}]"
    if attrs.get("data-action"):
        return f"data-action={attrs['data-action']}"
    if attrs.get("href"):
        return f"href={attrs['href']}"
    return f"webexplor://{action.kind}/{action.target}"


def _click_action_type(action: Action, attrs: dict[str, str]) -> str:
    input_type = attrs.get("type", "").lower()
    if attrs.get("href"):
        return "redirect"
    if input_type == "submit" or "submit" in action.target.lower():
        return "submit"
    if action.kind == "toggle":
        return "toggle"
    return "click"


def _call_repr(class_name: str, *args: str) -> str:
    return f"{class_name}({', '.join(repr(str(arg)) for arg in args)})"


def _normalized_query(query: str) -> str:
    kept: list[tuple[str, str]] = []
    for name, value in parse_qsl(query, keep_blank_values=True):
        lowered = name.lower()
        if lowered.startswith("utm_") or lowered.startswith("ref_"):
            continue
        if lowered in TRACKING_QUERY_NAMES:
            continue
        kept.append((name, value))
    return urlencode(sorted(kept), doseq=True)


def _is_auth_path(path: str) -> bool:
    normalized = path.rstrip("/").lower()
    return any(normalized.endswith(part) for part in AUTH_PATH_PARTS)


def _parse_action_fields(action_text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for match in re.finditer(
        r"(?P<key>[A-Za-z_][A-Za-z0-9_-]*)\s*[:=]\s*"
        r"(?P<quote>['\"]?)(?P<value>[^,'\")\s>]+)(?P=quote)",
        action_text,
    ):
        fields[match.group("key").lower()] = match.group("value")
    return fields


def _field_value(action_text: str, field_name: str) -> str | None:
    return _parse_action_fields(action_text).get(field_name)


def _tag_from_markup(action_text: str) -> str | None:
    match = re.search(r"<\s*([A-Za-z0-9_-]+)", action_text)
    if match:
        return match.group(1)
    return None
