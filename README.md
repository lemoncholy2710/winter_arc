# winter_arc

A lecture-video navigator that auto-generates chapters and searchable transcripts

## What it does today
- Downloads lecture audio and transcribes it with faster-whisper
- Stores timestamped transcripts in SQLite
- BM25 keyword search over 6 lectures
- Auto-generated chapters: topic shifts found from sentence embeddings, with keyword titles
- Streamlit app: search, chapter sidebar, click a result or a transcript line and the video plays from that second
- One command from a YouTube link to chapters: `python lecture_to_chapters.py "<url>" --lecture-id <id>`

## Planned
- Semantic and hybrid search
- Measured search accuracy (top 3 hits on 20 test questions)

## How to run
1. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
2. Build the database from the transcripts in `data/transcripts/`:
   ```
   python create_db.py
   python load_json.py data/transcripts/trees.json
   python load_json.py data/transcripts/mitochondria.json
   python load_json.py data/transcripts/dna.json
   python load_json.py data/transcripts/gcd.json
   python load_json.py data/transcripts/timing.json
   python load_json.py data/transcripts/macroeconomics.json
   ```
3. Start the app (chapters are read from `data/chapters/`):
   ```
   python -m streamlit run app.py
   ```
4. Search for something like `binary tree` and click a result, or pick a lecture in the sidebar and click a chapter.

To transcribe the lectures again from scratch, run `python process_all.py`.

## Project structure
- `pipeline/`: audio download, transcription, chapter detection and titles
- `lecture_to_chapters.py`, `process_lecture.py`, `process_all.py`: link to transcript and chapters
- `create_db.py`, `load_json.py`: SQLite tables and loader
- `search.py`: BM25 search
- `app.py`: Streamlit app
- `evaluation/`: Whisper model comparison and chapter scoring (`eval_chapters.py`)
- `reference/`: hand-written reference texts and hand-labelled chapter boundaries

## Results
Chapter detection against hand-labelled boundaries. A detected boundary counts if it is within 60 s of a real one. Settings were tuned on trees and gcd only; timing was held out and scored once.

| Lecture | Precision | Recall | F1 |
|---|---|---|---|
| trees (tuned) | 89% | 67% | 76% |
| gcd (tuned) | 100% | 56% | 71% |
| timing (held out) | 60% | 75% | 67% |

With only three lectures, one boundary moves the percentages a lot.

TODO: Whisper word error rate for tiny, base and small (Nidhi)

## Known limits
- The page can't follow the video, so there is no highlighting while it plays; each result and transcript line links to its timestamp instead
- Search matches exact words (BM25), so it can't find synonyms or paraphrases; semantic search is planned
- Transcripts come from the Whisper `base` model and contain mistakes, mostly on technical terms (for example "linear probing" came out as "linear program"), so a search for the correct term can miss a segment
- Segments are only a few seconds long, so several results from the same lecture can sit right next to each other
- Chapter titles are keyword-based (for example "Divisor, gcd, divides"); they can be generic or pick up Whisper errors ("Board", "free-bited diagram" on an unseen lecture); an optional LLM title mode exists but was not run
- Chapter detection was scored on only three lectures
- Only English lectures are supported; Hinglish was left out
- The database (`lectures.db`) is not stored in the repo, so it has to be built with `create_db.py` and `load_json.py` before the app is run

## Team
Bhavya and Nidhi