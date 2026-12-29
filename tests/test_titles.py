import json

import pipeline.titles as titles


def test_clean_title_strips_quotes_and_full_stop():
    assert titles.clean_title('"Greatest common divisor."\nSome extra line') == "Greatest common divisor"


def test_first_sentence_shortens_long_text():
    assert titles.first_sentence("Short one. Then more.") == "Short one."
    assert len(titles.first_sentence("a " * 100)) <= 70


def test_chapter_texts_split_windows_at_chapter_starts(tmp_path, monkeypatch):
    windows = [{"start": 0, "text": "alpha"}, {"start": 50, "text": "beta"}, {"start": 100, "text": "gamma"}]
    (tmp_path / "x.json").write_text(json.dumps({"windows": windows}))
    monkeypatch.setattr(titles, "WINDOW_DIR", tmp_path)
    assert titles.chapter_texts("x", [0, 100]) == ["alpha beta", "gamma"]


def test_keyword_titles_pick_what_makes_each_chapter_different():
    chapter_a = "binary tree node leaf binary tree node leaf binary tree the the the"
    chapter_b = "inflation interest rate inflation interest rate inflation interest rate the the"
    result = titles.keyword_titles([[chapter_a, chapter_b]])[0]
    assert "tree" in result[0].lower() and "inflation" in result[1].lower()
    assert "interest" not in result[0].lower()


def test_filler_words_are_never_keywords():
    result = titles.keyword_titles([["board board board right right okay okay tree tree tree", "other words here here"]])[0]
    assert "board" not in result[0].lower() and "tree" in result[0].lower()
