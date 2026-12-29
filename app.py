import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from search import build_index, load_segments, mmss, search


@st.cache_resource
def get_data():
    rows = load_segments()
    lectures, segs = {}, {}
    for lecture_id, title, url, start, text in rows:
        lectures[lecture_id] = (title, url)
        segs.setdefault(lecture_id, []).append((start, text))
    return rows, build_index(rows), lectures, segs


def embed_src(url, start):
    if "v=" in url:
        video_id = url.split("v=")[1].split("&")[0]
    else:
        video_id = url.split("?")[0].rstrip("/").split("/")[-1]
    return f"https://www.youtube.com/embed/{video_id}?start={start}&autoplay=1&rel=0"


def load_chapters(lecture_id, segs):
    path = Path("data/chapters") / f"{lecture_id}.json"
    if not path.exists():
        return []
    out = []
    for c in json.loads(path.read_text(encoding="utf-8"))["chapters"]:
        title = c.get("title") or next(
            (t for s, t in segs[lecture_id] if s >= c["start"]), "")[:60]
        out.append((int(c["start"]), title, c.get("fallback_title", "")))
    return out


def play(lecture_id, start):
    st.session_state.now = (lecture_id, int(start))


st.title("Lecture Navigator")
try:
    with st.spinner("Loading lectures and building the search index..."):
        rows, index, lectures, segs = get_data()
except Exception as exc:
    st.error("Could not load lectures.db. Build it first: run create_db.py, then "
             f"load_json.py for each file in data/transcripts/ (see the README). Details: {exc}")
    st.stop()
st.session_state.setdefault("now", None)

with st.sidebar:
    st.header("Chapters")
    pick = st.selectbox("Lecture", list(lectures), format_func=lambda i: lectures[i][0])
    chapters = load_chapters(pick, segs)
    if not chapters:
        st.caption("No chapters for this lecture yet.")
    for n, (start, title, first) in enumerate(chapters):
        st.button(f"{mmss(start)}  {title}", key=f"ch-{pick}-{n}",
                  on_click=play, args=(pick, start))
        if first:
            st.caption(first[:90])
query = st.text_input("Search the lectures", placeholder="e.g. binary tree")
player = st.container()

if query:
    with st.spinner("Searching..."):
        results = search(query, rows, index, k=10)
    if not results:
        st.info("No matches.")
    for n, (score, (lid, title, url, start, text)) in enumerate(results):
        st.markdown(f"**{title}** · {mmss(start)}")
        st.write(text)
        st.button(f"Play from {mmss(start)}", key=f"play-{n}",
                  on_click=play, args=(lid, start))

with player:
    if st.session_state.now:
        lid, start = st.session_state.now
        title, url = lectures[lid]
        st.caption(f"{title} from {mmss(start)}")
        components.html(
            f'<iframe width="100%" height="400" src="{embed_src(url, start)}" '
            'frameborder="0" allow="autoplay; encrypted-media; picture-in-picture" '
            'allowfullscreen></iframe>', height=410)
        with st.expander("Transcript (next 5 minutes, click a time to jump)", expanded=True):
            with st.container(height=300):
                for n, (s, t) in enumerate(segs[lid]):
                    if start - 30 <= s < start + 300:
                        st.button(f"{mmss(s)}  {t}", key=f"tr-{lid}-{n}",
                                  on_click=play, args=(lid, s))