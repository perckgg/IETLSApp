from backend.src.app.utils.text_processing import count_words, estimate_reading_time_minutes, split_paragraphs


def test_count_words_handles_hyphens_and_apostrophes() -> None:
    assert count_words("Climate-related risks don't disappear.") == 4


def test_split_paragraphs_removes_empty_chunks() -> None:
    text = "First paragraph.\n\n\nSecond paragraph.\n \nThird."
    assert split_paragraphs(text) == ["First paragraph.", "Second paragraph.", "Third."]


def test_estimate_reading_time_has_minimum_for_non_empty_text() -> None:
    assert estimate_reading_time_minutes(50) == 1
