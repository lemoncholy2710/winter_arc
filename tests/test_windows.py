from pipeline.windows import make_windows


def fake_segments(total_seconds=600, step=5.0):
    return [{"start": i * step, "end": (i + 1) * step, "text": f"sentence number {i}."}
            for i in range(int(total_seconds / step))]


def test_every_segment_lands_in_exactly_one_window_in_order():
    segments = fake_segments()
    windows = make_windows(segments)
    assert sum(w["n_segments"] for w in windows) == len(segments)
    joined = " ".join(w["text"] for w in windows)
    assert joined == " ".join(s["text"] for s in segments)


def test_windows_are_between_30_and_60_seconds():
    windows = make_windows(fake_segments())
    for w in windows[:-1]:
        assert 30 <= w["end"] - w["start"] <= 60
    assert windows[-1]["end"] - windows[-1]["start"] >= 30   # a short tail is merged into the previous window


def test_windows_do_not_overlap_and_ids_count_up():
    windows = make_windows(fake_segments())
    assert [w["window_id"] for w in windows] == list(range(len(windows)))
    for a, b in zip(windows, windows[1:]):
        assert a["end"] <= b["start"] + 1e-6


def test_short_tail_is_merged():
    windows = make_windows(fake_segments(total_seconds=100))   # 45 + 45 + 10: the 10 s tail joins the second window
    assert len(windows) == 2
