"""Tiny vector index: PDF pages -> overlapping chunks -> numpy matrix on disk.

Good for hundreds of documents. For more, swap for pgvector / OpenSearch behind the same API.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from pypdf import PdfReader

from common.embed import embed

from .schema import Chunk

INDEX_DIR = Path(__file__).parent / "index"
CHUNK_CHARS, OVERLAP = 900, 150


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def split(text: str) -> list[str]:
    """Sentence-aware windows of ~CHUNK_CHARS with OVERLAP chars carried over."""
    if len(text) <= CHUNK_CHARS:
        return [text] if text else []
    out, start = [], 0
    while start < len(text):
        end = min(start + CHUNK_CHARS, len(text))
        if end < len(text):  # back off to the last sentence end inside the window
            cut = text.rfind(". ", start + CHUNK_CHARS // 2, end)
            end = cut + 1 if cut != -1 else end
        out.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - OVERLAP, start + 1)
    return out


def pdf_chunks(path: Path, start_id: int = 0) -> list[Chunk]:
    chunks = []
    for page_no, page in enumerate(PdfReader(path).pages, start=1):
        for piece in split(_clean(page.extract_text() or "")):
            chunks.append(Chunk(id=start_id + len(chunks), doc=path.name, page=page_no, text=piece))
    return chunks


class Index:
    def __init__(self, chunks: list[Chunk] | None = None, vectors: np.ndarray | None = None):
        self.chunks = chunks or []
        self.vectors = vectors if vectors is not None else np.zeros((0, 0), dtype=np.float32)

    @property
    def docs(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for c in self.chunks:
            counts[c.doc] = max(counts.get(c.doc, 0), c.page)
        return counts  # doc -> pages

    def add_pdf(self, path: Path) -> int:
        self.remove(path.name)  # re-ingest replaces
        new = pdf_chunks(path, start_id=len(self.chunks))
        if not new:
            return 0
        vecs = embed([c.text for c in new])
        self.chunks += new
        self.vectors = vecs if self.vectors.size == 0 else np.vstack([self.vectors, vecs])
        return len(new)

    def remove(self, doc: str) -> None:
        keep = [i for i, c in enumerate(self.chunks) if c.doc != doc]
        if len(keep) == len(self.chunks):
            return
        self.vectors = self.vectors[keep] if keep else np.zeros((0, 0), dtype=np.float32)
        self.chunks = [c.model_copy(update={"id": n}) for n, c in enumerate(self.chunks[i] for i in keep)]

    def search(self, query: str, k: int = 5) -> list[tuple[Chunk, float]]:
        if not self.chunks:
            return []
        scores = self.vectors @ embed([query], is_query=True)[0]
        top = np.argsort(-scores)[:k]
        return [(self.chunks[i], float(scores[i])) for i in top]

    def save(self, d: Path = INDEX_DIR) -> None:
        d.mkdir(parents=True, exist_ok=True)
        np.save(d / "vectors.npy", self.vectors)
        (d / "chunks.json").write_text(json.dumps([c.model_dump() for c in self.chunks], ensure_ascii=False))

    @classmethod
    def load(cls, d: Path = INDEX_DIR) -> "Index":
        if not (d / "chunks.json").exists():
            return cls()
        chunks = [Chunk(**c) for c in json.loads((d / "chunks.json").read_text())]
        return cls(chunks, np.load(d / "vectors.npy"))
