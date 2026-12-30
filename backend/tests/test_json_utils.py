from backend.src.app.utils.json_utils import coerce_json_object


def test_coerce_json_object_salvages_completed_items_from_truncated_array():
    raw = """
{
  "items": [
    {"word_or_phrase":"privacy","priority_score":7},
    {"word_or_phrase":"lawsuit","priority_score":8},
    {"word_or_phrase":"mass shooters","priority_score":7,
"""

    result = coerce_json_object(raw)

    assert result == {
        "items": [
            {"word_or_phrase": "privacy", "priority_score": 7},
            {"word_or_phrase": "lawsuit", "priority_score": 8},
        ]
    }


def test_coerce_json_object_preserves_normal_json():
    result = coerce_json_object('{"items":[{"word_or_phrase":"loan"}],"article_level":"B2"}')

    assert result["article_level"] == "B2"
    assert result["items"][0]["word_or_phrase"] == "loan"
