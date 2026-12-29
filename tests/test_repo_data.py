"""Sanity checks on the files that are committed to the repo (they run in a second, so they catch broken data early)."""
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
LECTURES = [lec["lecture_id"] for lec in json.loads((ROOT / "lectures.json").read_text(encoding="utf-8"))]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


@pytest.mark.parametrize("lecture_id", LECTURES)
def test_transcript_is_in_the_agreed_format(lecture_id):
    path = ROOT / "data/transcripts" / f"{lecture_id}.json"
    if not path.exists():
        pytest.skip("transcript not in the repo")
    data = load(f"data/transcripts/{lecture_id}.json")
    assert data["lecture_id"] == lecture_id and data["url"] and data["title"]
    segments = data["segments"]
    assert segments and all(s["end"] >= s["start"] and s["text"].strip() for s in segments)
    assert [s["start"] for s in segments] == sorted(s["start"] for s in segments)


@pytest.mark.parametrize("lecture_id", LECTURES)
def test_windows_and_embeddings_match(lecture_id):
    path = ROOT / "data/windows" / f"{lecture_id}.json"
    if not path.exists():
        pytest.skip("windows not in the repo")
    windows = load(f"data/windows/{lecture_id}.json")["windows"]
    vectors = np.load(ROOT / "data/windows" / f"{lecture_id}.npy")
    assert len(windows) == len(vectors)
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-3)     # every row has length 1


@pytest.mark.parametrize("lecture_id", LECTURES)
def test_chapter_file_is_what_the_app_expects(lecture_id):
    path = ROOT / "data/chapters" / f"{lecture_id}.json"
    if not path.exists():
        pytest.skip("chapters not in the repo")
    data = load(f"data/chapters/{lecture_id}.json")
    chapters = data["chapters"]
    starts = [c["start"] for c in chapters]
    assert data["lecture_id"] == lecture_id
    assert starts[0] == 0 and starts == sorted(set(starts))
    assert all(isinstance(c["title"], str) and c["title"].strip() for c in chapters)


@pytest.mark.parametrize("file", ["reference/questions_nidhi.json", "reference/questions_bhavya.json"])
def test_test_questions_point_inside_their_lecture(file):
    if not (ROOT / file).exists():
        pytest.skip(f"{file} not in the repo")
    for q in load(file):
        if not q["question"].strip():
            continue                                    # a template entry that is not filled in yet
        transcript = ROOT / "data/transcripts" / f"{q['lecture_id']}.json"
        if not transcript.exists():
            continue
        minutes, seconds = q["answer_time"].split(":")[-2:]
        end = load(f"data/transcripts/{q['lecture_id']}.json")["segments"][-1]["end"]
        assert int(minutes) * 60 + int(seconds) <= end, q["id"]
        assert q["type"] in {"keyword", "paraphrase"}, q["id"]
