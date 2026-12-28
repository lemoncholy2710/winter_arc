"""Semantic search: embed segments and rank them by cosine similarity."""
import numpy as np

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def build_embeddings(rows, context=2):
    """rows come from search.load_segments(). Each segment is embedded together
    with the next `context` segments of the same lecture, because a segment of a
    few seconds is too short to carry much meaning on its own."""
    texts = []
    for i, r in enumerate(rows):
        parts = [r[4]]
        for j in range(i + 1, min(i + 1 + context, len(rows))):
            if rows[j][0] != r[0]:
                break
            parts.append(rows[j][4])
        texts.append(" ".join(parts))
    return get_model().encode(texts, batch_size=64, normalize_embeddings=True,
                              show_progress_bar=True)


def semantic_search(query, rows, vecs, k=5):
    """Returns [(score, row), ...] in the same shape as search.search()."""
    q = get_model().encode([query], normalize_embeddings=True)[0]
    scores = vecs @ q  # vectors are normalised, so this is the cosine similarity
    top = np.argsort(-scores)[:k]
    return [(float(scores[i]), rows[i]) for i in top]