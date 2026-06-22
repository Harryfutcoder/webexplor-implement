from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
from html.parser import HTMLParser
from urllib.parse import urlsplit, urlunsplit

from .types import Action, Page, State


CLICKABLE_INPUT_TYPES = {"button", "submit", "reset", "checkbox", "radio"}
INPUTTABLE_TYPES = {
    "",
    "date",
    "email",
    "number",
    "password",
    "search",
    "tel",
    "text",
    "time",
    "url",
}


@dataclass(frozen=True)
class PreprocessResult:
    state: State
    actions: tuple[Action, ...]
    is_new_state: bool


class HtmlFeatureExtractor(HTMLParser):
    """Extract raw tag sequence plus operable elements from an HTML page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[str] = []
        self._candidate_actions: list[Action] = []
        self._action_bases: dict[str, int] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        normalized_tag = tag.lower()
        attrs_dict = {name.lower(): value or "" for name, value in attrs}
        self.tags.append(normalized_tag)

        action = self._action_from_element(normalized_tag, attrs_dict)
        if action is not None:
            self._candidate_actions.append(action)

    def _action_from_element(
        self, tag: str, attrs: dict[str, str]
    ) -> Action | None:
        if _is_hidden_or_disabled(tag, attrs):
            return None

        kind: str | None = None
        if tag == "a" and attrs.get("href"):
            kind = "click"
        elif tag == "button":
            kind = "click"
        elif tag == "select":
            kind = "select"
        elif tag == "textarea":
            kind = "input"
        elif tag == "input":
            input_type = attrs.get("type", "text").lower()
            if input_type in CLICKABLE_INPUT_TYPES:
                kind = "click" if input_type in {"button", "submit", "reset"} else "toggle"
            elif input_type in INPUTTABLE_TYPES:
                kind = "input"

        if kind is None:
            return None

        target = _element_target(tag, attrs)
        base = f"{kind}:{target}"
        action_id = self._dedupe_action_id(base)
        return Action(
            id=action_id,
            kind=kind,
            target=target,
            value=_default_value_for(attrs),
            text=attrs.get("aria-label", "") or attrs.get("title", ""),
            attrs=tuple(sorted(attrs.items())),
        )

    def _dedupe_action_id(self, base: str) -> str:
        seen = self._action_bases.get(base, 0)
        self._action_bases[base] = seen + 1
        if seen == 0:
            return base
        return f"{base}#{seen + 1}"


class StateRegistry:
    """State abstraction from Algorithm 2 in the paper."""

    def __init__(self, similarity_threshold: float = 0.8) -> None:
        self.similarity_threshold = similarity_threshold
        self._states: list[State] = []

    @property
    def states(self) -> tuple[State, ...]:
        return tuple(self._states)

    def abstract_page(self, page: Page) -> PreprocessResult:
        tags, actions = extract_html_features(page.html)
        normalized_url = normalize_url(page.url)

        for state in self._states:
            if normalize_url(state.url) != normalized_url:
                continue
            if tag_similarity(tags, state.tag_sequence) > self.similarity_threshold:
                return PreprocessResult(state=state, actions=actions, is_new_state=False)

        state = State(
            id=f"s{len(self._states)}",
            url=page.url,
            tag_sequence=tags,
            html=page.html,
        )
        self._states.append(state)
        return PreprocessResult(state=state, actions=actions, is_new_state=True)


def extract_html_features(html: str) -> tuple[tuple[str, ...], tuple[Action, ...]]:
    parser = HtmlFeatureExtractor()
    parser.feed(html)
    parser.close()
    return tuple(parser.tags), tuple(parser._candidate_actions)


def tag_similarity(left: tuple[str, ...], right: tuple[str, ...]) -> float:
    if not left and not right:
        return 1.0
    return SequenceMatcher(a=left, b=right, autojunk=False).ratio()


def normalize_url(url: str) -> str:
    parsed = urlsplit(url)
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, parsed.query, ""))


def _is_hidden_or_disabled(tag: str, attrs: dict[str, str]) -> bool:
    if "disabled" in attrs or attrs.get("aria-hidden", "").lower() == "true":
        return True
    if tag == "input" and attrs.get("type", "").lower() == "hidden":
        return True
    style = attrs.get("style", "").replace(" ", "").lower()
    return "display:none" in style or "visibility:hidden" in style


def _element_target(tag: str, attrs: dict[str, str]) -> str:
    for key in ("data-action", "id", "name", "href", "value"):
        value = attrs.get(key)
        if value:
            return value
    return tag


def _default_value_for(attrs: dict[str, str]) -> str | None:
    input_type = attrs.get("type", "text").lower()
    if input_type == "email":
        return "webexplor@example.test"
    if input_type == "number":
        return "1"
    if input_type == "url":
        return "https://example.test"
    if input_type in INPUTTABLE_TYPES:
        return "webexplor"
    return None
