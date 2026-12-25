import streamlit as st
import streamlit.components.v1 as components

from search import build_index, load_segments, mmss, search


@st.cache_resource
def get_index():
    rows = load_segments()
    return rows, build_index(rows)


def embed_src(url, start):
    """Turn a YouTube link into an embed address that starts at the given second."""
    if "v=" in url:
        video_id = url.split("v=")[1].split("&")[0]
    else:
        video_id = url.split("?")[0].rstrip("/").split("/")[-1]
    return f"https://www.youtube.com/embed/{video_id}?start={start}&autoplay=1&rel=0"


st.title("Lecture Navigator")

rows, index = get_index()

if "now_playing" not in st.session_state:
    st.session_state.now_playing = None

query = st.text_input("Search the lectures", placeholder="e.g. binary tree")

player = st.container()

if query:
    results = search(query, rows, index, k=10)
    if not results:
        st.info("No matches.")
    for n, (score, (lecture_id, title, url, start, text)) in enumerate(results):
        st.markdown(f"**{title}** · {mmss(start)}")
        st.write(text)
        if st.button(f"Play from {mmss(start)}", key=f"play-{n}"):
            st.session_state.now_playing = (title, url, int(start))

with player:
    if st.session_state.now_playing:
        title, url, start = st.session_state.now_playing
        st.caption(f"{title} from {mmss(start)}")
        components.html(
            f'<iframe width="100%" height="400" src="{embed_src(url, start)}" '
            'title="Lecture video" frameborder="0" '
            'allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>',
            height=410,
        )