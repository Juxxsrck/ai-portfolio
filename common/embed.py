"""Local embeddings via Ollama (free). Used by every provider: Claude has no embeddings API."""
from __future__ import annotations

import os

import numpy as np

EMBED_MODEL = os.getenv("EMBED_MODEL", "qwen3-embedding:0.6b")
QUERY_INSTRUCT = "Instruct: Given a question, retrieve document passages that answer it\nQuery: "


def embed(texts: list[str], is_query: bool = False) -> np.ndarray:
    """Return L2-normalized float32 vectors, shape (len(texts), dim)."""
    import ollama

    if is_query:
        texts = [QUERY_INSTRUCT + t for t in texts]
    vecs = np.asarray(ollama.embed(model=EMBED_MODEL, input=texts).embeddings, dtype=np.float32)
    return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
