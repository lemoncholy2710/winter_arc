# winter_arc

A lecture-video navigator that auto-generates chapters and searchable transcripts

## What it does today
- Downloads lecture audio and transcribes it with faster-whisper
- Stores timestamped transcripts in SQLite
- BM25 keyword search over 6 lectures
- Auto-generated chapters: topic shifts found from sentence embeddings, with keyword titles
- Streamlit app: search, chapter sidebar, click a result or a transcript line and the video plays from that second
- One command from a YouTube link to chapters: `python lecture_to_chapters.py "<url>" --lecture-id <id>`
- Semantic and hybrid search (multilingual embeddings with cosine similarity, combined with BM25 by reciprocal rank fusion), evaluated offline on 20 test questions

## Planned
- Semantic and hybrid search inside the app
- Deployment on Streamlit Community Cloud

## How to run

**The app** (needs only streamlit and rank_bm25):
```
pip install -r requirements.txt
python -m streamlit run app.py
```
On first start the app builds `lectures.db` from `data/transcripts/`, and reads chapters from `data/chapters/`. Search for something like `binary tree` and click a result, or pick a lecture in the sidebar and click a chapter.

**The pipeline** (transcription, embeddings, chapters, evaluation):
```
pip install -r requirements-pipeline.txt
python lecture_to_chapters.py "<youtube url>" --lecture-id <id>
```
To transcribe all lectures again from scratch, run `python process_all.py`.

**The tests:**
```
pip install -r requirements-dev.txt
python -m pytest
```

## Project structure
- `pipeline/`: audio download, transcription, chapter detection and titles
- `lecture_to_chapters.py`, `process_lecture.py`, `process_all.py`: link to transcript and chapters
- `create_db.py`, `load_json.py`: SQLite tables and loader
- `search.py`: BM25 search
- `app.py`: Streamlit app
- `evaluation/`: Whisper model comparison and chapter scoring (`eval_chapters.py`)
- `reference/`: hand-written reference texts and hand-labelled chapter boundaries
- `semantic.py`: semantic search (embeddings and cosine similarity)
- `evaluation/search_eval.py`: top-3 hit rate for keyword, semantic and hybrid search
- `tests/`: pytest tests for the pipeline, scoring and committed data
- `requirements.txt` (app), `requirements-pipeline.txt` (offline pipeline), `requirements-dev.txt` (tests)

## Results
Chapter detection against hand-labelled boundaries. A detected boundary counts if it is within 60 s of a real one. Settings were tuned on trees and gcd only; timing was held out and scored once.

| Lecture | Precision | Recall | F1 |
|---|---|---|---|
| trees (tuned) | 89% | 67% | 76% |
| gcd (tuned) | 100% | 56% | 71% |
| timing (held out) | 60% | 75% | 67% |

Only trees, gcd and timing have hand-labelled chapters, so the smoothing comparison covers only those three; dna, macroeconomics and mitochondria are unscored.
With only three lectures, one boundary moves the percentages a lot.

### Search accuracy
20 test questions (10 each from Bhavya and Nidhi, half keyword-style and half paraphrased). A result counts as a hit if it is in the right lecture and starts within 30 s of the answer; top 3 results count.

| Questions | Keyword (BM25) | Semantic | Hybrid |
|---|---|---|---|
| All 20 | 15/20 | 16/20 | 16/20 |
| Keyword-style (10) | 10/10 | 9/10 | 9/10 |
| Paraphrased (10) | 5/10 | 7/10 | 7/10 |

Semantic and hybrid search help on paraphrased questions and not on keyword-style ones. With 20 questions, one question is 5 percentage points. Measured on Colab; the app itself uses keyword search only.

| Whisper model | WER | Speed (x realtime) |
|---|---|---|
| tiny | 8.8% | 12.0 |
| base | 4.7% | 6.3 |
| small | 5.5% | 1.5 |

Measured on 6 minutes of hand-corrected transcripts (3 clips: trees_1300s, timing_600s, gcd_600s).

Per clip (WER %):

| Clip | tiny | base | small |
|---|---|---|---|
| trees_1300s | 10.0% | 3.9% | 6.7% |
| timing_600s | 8.5% | 7.6% | 7.4% |
| gcd_600s | 8.0% | 2.6% | 2.8% |

base had the lowest word error rate overall; small was not better and ran slower.

## Known limits
- The page can't follow the video, so there is no highlighting while it plays; each result and transcript line links to its timestamp instead
- Search matches exact words (BM25), so it can't find synonyms or paraphrases; semantic search is planned
- Transcripts come from the Whisper `base` model and contain mistakes, mostly on technical terms (for example "linear probing" came out as "linear program"), so a search for the correct term can miss a segment
- Segments are only a few seconds long, so several results from the same lecture can sit right next to each other
- Chapter titles are keyword-based (for example "Divisor, gcd, divides"); they can be generic or pick up Whisper errors ("Board", "free-bited diagram" on an unseen lecture); an optional LLM title mode exists but was not run
- Chapter detection was scored on only three lectures
- Only English lectures are supported; Hinglish was left out
- The database (`lectures.db`) is not stored in the repo, so it has to be built with `create_db.py` and `load_json.py` before the app is run
- The app uses keyword search only; semantic and hybrid search were evaluated but are not in the app yet
- Search accuracy was measured on only 20 questions

## Team
Bhavya and Nidhi