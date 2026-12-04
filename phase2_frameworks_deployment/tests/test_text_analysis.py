from universal_file_engine.text_analysis import analyze_text


def test_analyze_text_returns_expected_summary() -> None:
    result = analyze_text("Hello world. Hello Python!")
    assert result["words"] == 4
    assert result["sentences"] == 2
    assert result["top_words"][0] == {"word": "hello", "count": 2}
