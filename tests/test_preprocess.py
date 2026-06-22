from webexplor.preprocess import StateRegistry, extract_html_features
from webexplor.types import Page


def test_valid_actions_filter_disabled_inputs() -> None:
    _, actions = extract_html_features(
        """
        <html><body>
          <a data-action="nav:add" href="/add">Add</a>
          <input data-action="fill:name" type="text">
          <input data-action="fill:done" type="text" disabled>
          <button data-action="submit:item">Save</button>
        </body></html>
        """
    )

    assert [action.id for action in actions] == [
        "click:nav:add",
        "input:fill:name",
        "click:submit:item",
    ]


def test_state_registry_merges_same_url_similar_tag_structure() -> None:
    registry = StateRegistry(similarity_threshold=0.8)

    first = registry.abstract_page(
        Page(
            url="toy://items",
            html="<html><body><table><tr><td>A</td></tr></table></body></html>",
        )
    )
    second = registry.abstract_page(
        Page(
            url="toy://items",
            html="<html><body><table><tr><td>B</td></tr></table></body></html>",
        )
    )

    assert first.is_new_state is True
    assert second.is_new_state is False
    assert first.state.id == second.state.id
