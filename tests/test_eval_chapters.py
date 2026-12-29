import json

from evaluation.eval_chapters import load_starts, score


def test_perfect_match():
    hits, p, r, f1 = score([100, 200, 300], [100, 200, 300])
    assert (hits, p, r, f1) == (3, 1.0, 1.0, 1.0)


def test_within_tolerance_counts_and_outside_does_not():
    assert score([100], [150], tolerance=60)[0] == 1
    assert score([100], [200], tolerance=60)[0] == 0


def test_one_real_boundary_can_only_be_matched_once():
    hits, precision, recall, _ = score([100], [95, 105])
    assert hits == 1 and precision == 0.5 and recall == 1.0


def test_nothing_detected():
    assert score([100, 200], []) == (0, 0.0, 0.0, 0.0)


def test_chapter_at_zero_is_not_a_boundary(tmp_path):
    path = tmp_path / "chapters.json"
    path.write_text(json.dumps({"lecture_id": "x", "chapters": [{"start": 300}, {"start": 0}, {"start": 90}]}))
    assert load_starts(path) == [90, 300]
