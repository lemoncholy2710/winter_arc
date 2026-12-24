# winter\_arc

A lecture-video navigator that auto-generates chapters and searchable transcripts



\## What it does today

\- Downloads lecture audio and transcribes it with faster-whisper

\- Stores timestamped transcripts in SQLite

\- BM25 keyword search over 6 lectures

\- Streamlit app: search, click a result, and the video plays from that second



\## Planned

\- Auto-generated chapters

\- Semantic and hybrid search

\- Measured accuracy results (Whisper word error rate, chapter boundaries, search)



\## How to run

1\. Install the libraries:

&#x20;  ```

&#x20;  pip install -r requirements.txt

&#x20;  ```

2\. Build the database from the transcripts in `data/transcripts/`:

&#x20;  ```

&#x20;  python create\_db.py

&#x20;  python load\_json.py data/transcripts/trees.json

&#x20;  python load\_json.py data/transcripts/mitochondria.json

&#x20;  python load\_json.py data/transcripts/dna.json

&#x20;  python load\_json.py data/transcripts/gcd.json

&#x20;  python load\_json.py data/transcripts/timing.json

&#x20;  python load\_json.py data/transcripts/macroeconomics.json

&#x20;  ```

3\. Start the app:

&#x20;  ```

&#x20;  python -m streamlit run app.py

&#x20;  ```

4\. Search for something like `binary tree` and click a result.



To transcribe the lectures again from scratch, run `python process\_all.py`.



\## Project structure

\- `pipeline/`: audio download and transcription

\- `process\_lecture.py`, `process\_all.py`: link to transcript JSON

\- `create\_db.py`, `load\_json.py`: SQLite tables and loader

\- `search.py`: BM25 search

\- `app.py`: Streamlit app

\- `evaluation/`, `reference/`: Whisper model comparison and hand-written reference texts



\## Results

TODO: Whisper word error rate for tiny, base and small (Nidhi, Day 5)



\## Known limits

\- The page can't follow the video, so there is no highlighting while it plays; each result links to its timestamp instead

\- Search matches exact words (BM25), so it can't find synonyms or paraphrases; semantic search is planned

\- Transcripts come from the Whisper `base` model and contain mistakes, mostly on technical terms (for example "linear probing" came out as "linear program"), so a search for the correct term can miss a segment

\- Segments are only a few seconds long, so several results from the same lecture can sit right next to each other

\- Only English lectures are supported; Hinglish was left out

\- The database (`lectures.db`) is not stored in the repo, so it has to be built with `create\_db.py` and `load\_json.py` before the app is run



\## Team

Bhavya and Nidhi

