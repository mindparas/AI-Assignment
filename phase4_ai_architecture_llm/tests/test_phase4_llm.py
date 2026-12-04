from learning_lab.llm.benchmark import _extract_final_number


def test_numeric_answer_extraction():
    assert _extract_final_number("42") == "42"
    assert _extract_final_number("The answer is 1,250.") == "1250"
    assert _extract_final_number("No number here") is None
