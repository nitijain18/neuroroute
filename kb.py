import pathlib, numpy as np
from router import embed

_chunks, _vecs = None, None

def _load():
    global _chunks, _vecs
    if _chunks is not None:
        return
    _chunks = []
    for f in sorted(pathlib.Path("data/kb").glob("*.md")):
        lines = [l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        title = lines[0].lstrip("# ").strip()
        for l in lines[1:]:
            _chunks.append(f"[{title}] {l}")
    _vecs = embed(_chunks)

def retrieve(query, k=4):
    _load()
    sims = _vecs @ embed([query])[0]
    top = np.argsort(-sims)[:k]
    return [_chunks[i] for i in top]

def retrieve_scored(query, k=4):
    _load()
    sims = _vecs @ embed([query])[0]
    top = np.argsort(-sims)[:k]
    return [_chunks[i] for i in top], [float(sims[i]) for i in top]