import numpy as np

from pipeline.chapters import build_chapters, detect_boundaries, first_sentence, gap_scores


def three_topic_lecture(per_topic=10, seed=0):
    """Windows 0-9 are about topic A, 10-19 about topic B, 20-29 about topic C (unit vectors with a little noise)."""
    rng = np.random.default_rng(seed)
    centres = np.eye(3, 24)
    vectors = np.vstack([c + 0.05 * rng.normal(size=(per_topic, 24)) for c in centres])
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    starts = [i * 45.0 for i in range(len(vectors))]
    return vectors, starts, starts[-1] + 45


def test_gap_scores_has_one_score_per_gap():
    vectors, _, _ = three_topic_lecture()
    assert len(gap_scores(vectors, smooth=1)) == len(vectors) - 1
    assert len(gap_scores(vectors, smooth=3)) == len(vectors) - 1


def test_finds_the_two_topic_changes():
    vectors, starts, end = three_topic_lecture()
    for smooth in (1, 2, 3):
        found = detect_boundaries(gap_scores(vectors, smooth), starts, end, threshold_std=0.5, min_chapter=90)
        assert found == [10, 20], f"smooth={smooth}"


def test_identical_windows_give_no_chapters():
    vectors = np.tile(np.eye(1, 24), (20, 1))
    starts = [i * 45.0 for i in range(20)]
    assert detect_boundaries(gap_scores(vectors, 2), starts, 900.0) == []


def test_too_few_windows_gives_no_chapters():
    vectors = np.eye(3, 8)
    assert detect_boundaries(gap_scores(vectors, 1), [0, 45, 90], 135.0) == []


def test_min_chapter_keeps_boundaries_apart():
    vectors, starts, end = three_topic_lecture()
    found = detect_boundaries(gap_scores(vectors, 1), starts, end, threshold_std=-1.0, min_chapter=300)
    times = [starts[w] for w in found]
    assert all(b - a >= 300 for a, b in zip(times, times[1:]))
    assert all(t >= 300 and end - t >= 300 for t in times)      # no tiny chapter at either end


def test_build_chapters_starts_at_zero_and_uses_first_sentence():
    windows = [{"start": 0.9, "text": "Hello class. More text."}, {"start": 45.2, "text": "Now trees! Next."}]
    chapters = build_chapters(windows, [1])
    assert chapters == [{"start": 0, "title": "Hello class."}, {"start": 45, "title": "Now trees!"}]


def test_first_sentence_is_shortened():
    long_title = first_sentence("word " * 40)
    assert len(long_title) <= 70 and long_title.endswith("\u2026")
