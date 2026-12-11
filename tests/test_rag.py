import numpy as np
from fastapi.testclient import TestClient

import rag.app as app_module
import rag.service as service
from rag.schema import Answer, Chunk, LLMAnswer, LLMCitation
from rag.store import Index, split

client = TestClient(app_module.app)

CHUNKS = [
    Chunk(id=0, doc="policy.pdf", page=1, text="Online purchases can be returned within 30 calendar days."),
    Chunk(id=1, doc="policy.pdf", page=2, text="Tents have a 2-year warranty."),
]


def fake_index(monkeypatch, scores=(0.8, 0.4)):
    ix = Index(list(CHUNKS), np.eye(2, dtype=np.float32))
    monkeypatch.setattr(service.Index, "search", lambda self, q, k=4: [(c, s) for c, s in zip(self.chunks, scores)])
    return ix


def fake_llm(monkeypatch, result: LLMAnswer):
    monkeypatch.setattr(service, "structured", lambda *a, **k: result)


def test_split_overlaps_and_covers_text():
    text = " ".join(f"Sentence number {i} is here." for i in range(200))
    parts = split(text)
    assert len(parts) > 1 and all(len(p) <= 900 for p in parts)
    assert parts[0][-50:].split()[-1] in parts[1]  # overlap carried over


def test_verified_and_fake_citations(monkeypatch):
    ix = fake_index(monkeypatch)
    fake_llm(monkeypatch, LLMAnswer(answerable=True, answer="30 days [0].", citations=[
        LLMCitation(source_id=0, quote="returned within 30 calendar days"),
        LLMCitation(source_id=1, quote="Tents have a lifetime warranty"),  # not in text
        LLMCitation(source_id=99, quote="invented source"),  # dropped
    ]))
    a = service.answer("return window?", ix)
    assert a.answerable and a.answer == "30 days."
    assert [(c.page, c.verified) for c in a.citations] == [(1, True), (2, False)]


def test_low_retrieval_score_refuses_without_llm(monkeypatch):
    ix = fake_index(monkeypatch, scores=(0.1, 0.05))
    monkeypatch.setattr(service, "structured", lambda *a, **k: (_ for _ in ()).throw(AssertionError("called")))
    a = service.answer("CEO salary?", ix)
    assert not a.answerable and a.citations == []


def test_answerable_without_citations_is_refused(monkeypatch):
    ix = fake_index(monkeypatch)
    fake_llm(monkeypatch, LLMAnswer(answerable=True, answer="Probably 30 days", citations=[]))
    assert not service.answer("return window?", ix).answerable


def test_ask_endpoint(monkeypatch):
    monkeypatch.setattr(app_module, "index", Index(list(CHUNKS)))
    monkeypatch.setattr(app_module, "answer", lambda q, ix: Answer(answerable=False, answer="no", citations=[], retrieved=[]))
    r = client.post("/api/ask", json={"question": "hola?"})
    assert r.status_code == 200 and r.json()["answerable"] is False


def test_upload_rejects_non_pdf():
    r = client.post("/api/documents", files={"file": ("x.txt", b"hello", "text/plain")})
    assert r.status_code == 400


def test_file_endpoint_blocks_traversal():
    assert client.get("/api/documents/..%2F..%2Fpyproject.toml/file").status_code == 404
