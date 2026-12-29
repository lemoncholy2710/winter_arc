from evaluation.compute_wer import normalize, numbers_to_digits


def test_case_punctuation_and_apostrophes():
    assert normalize("Don't STOP, now!") == "dont stop now"


def test_hyphens_become_spaces():
    assert normalize("re-hash") == "re hash"


def test_spelled_out_numbers_become_digits():
    assert numbers_to_digits(["two", "twenty", "twenty", "one", "ninety", "nine"]) == ["2", "20", "21", "99"]
    assert normalize("I have twenty one nodes") == "i have 21 nodes"


def test_digit_separators_are_joined():
    assert normalize("1,000 nodes") == "1000 nodes"


def test_numbers_can_be_left_alone():
    assert normalize("two nodes", numbers=False) == "two nodes"
