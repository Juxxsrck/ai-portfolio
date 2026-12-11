"""Chat-with-your-PDFs API.  Run: uv run uvicorn rag.app:app --reload --port 8001"""
import re
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse

from common.embed import EMBED_MODEL
from common.llm import LLMError, model_name

from .ingest import DEFAULT_DOCS
from .schema import Answer, Question
from .service import answer
from .store import Index

app = FastAPI(title="Chat with your PDFs (RAG)", version="1.0")
STATIC = Path(__file__).parent / "static"
UPLOADS = Path(__file__).parent / "uploads"
MAX_MB = 20

index = Index.load()
lock = threading.Lock()  # index mutations are not concurrent-safe


def _doc_path(name: str) -> Path | None:
    for folder in (UPLOADS, DEFAULT_DOCS):
        p = folder / name
        if p.is_file() and p.parent == folder:  # no path traversal
            return p
    return None


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "model": model_name(), "embeddings": EMBED_MODEL, "chunks": len(index.chunks)}


@app.get("/api/documents")
def documents():
    return [{"doc": d, "pages": p} for d, p in sorted(index.docs.items())]


@app.get("/api/documents/{name}/file", include_in_schema=False)
def document_file(name: str):
    p = _doc_path(name)
    if not p:
        raise HTTPException(404, "Document not found")
    return FileResponse(p, media_type="application/pdf")


@app.post("/api/documents")
async def upload(file: UploadFile):
    name = re.sub(r"[^\w.\-]", "_", Path(file.filename or "").name)
    if not name.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")
    data = await file.read()
    if len(data) > MAX_MB * 1024 * 1024:
        raise HTTPException(400, f"Max {MAX_MB} MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "Not a valid PDF")
    UPLOADS.mkdir(exist_ok=True)
    path = UPLOADS / name
    path.write_bytes(data)
    with lock:
        n = index.add_pdf(path)
        index.save()
    if n == 0:
        raise HTTPException(422, "No text found (scanned PDF? OCR is not enabled in this demo)")
    return {"doc": name, "chunks": n}


@app.post("/api/ask", response_model=Answer)
def ask(q: Question):
    if not index.chunks:
        raise HTTPException(409, "No documents indexed yet")
    try:
        return answer(q.question, index)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
