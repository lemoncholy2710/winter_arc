import sys

from evaluation import tune_chapters


def test_refuses_to_tune_on_the_held_out_lecture(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["tune_chapters", "--tune", "trees", "timing"])
    assert tune_chapters.main() == 2
    assert "held-out" in capsys.readouterr().out
