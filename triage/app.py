"""Ticket triage API.  Run: uv run uvicorn triage.app:app --reload"""
import csv
import io
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from common.llm import LLMError, model_name

from .schema import TicketIn, Triage
from .service import triage

app = FastAPI(title="AI Ticket Triage", version="1.0")
STATIC = Path(__file__).parent / "static"
MAX_BATCH = 200


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "model": model_name()}


@app.post("/api/triage", response_model=Triage)
def triage_one(ticket: TicketIn):
    try:
        return triage(ticket)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/triage/batch")
async def triage_batch(file: UploadFile):
    """CSV with a `text` column (optional `subject`) -> same CSV with triage columns added."""
    raw = (await file.read()).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(raw)))
    if not rows or "text" not in rows[0]:
        raise HTTPException(400, "CSV must have a 'text' column")
    if len(rows) > MAX_BATCH:
        raise HTTPException(400, f"Max {MAX_BATCH} rows per batch")

    fields = list(rows[0].keys()) + list(Triage.model_fields) + ["error"]
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        try:
            result = triage(TicketIn(text=row["text"], subject=row.get("subject") or None))
            row.update(result.model_dump(mode="json"))
        except Exception as exc:  # keep going; report per-row failures
            row["error"] = str(exc)[:200]
        writer.writerow(row)
    out.seek(0)
    name = f"triaged-{int(time.time())}.csv"
    return StreamingResponse(
        iter([out.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
