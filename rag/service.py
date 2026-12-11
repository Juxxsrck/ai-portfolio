import re
import unicodedata

from common.llm import structured

from .schema import Answer, Citation, LLMAnswer
from .store import Index

TOP_K = 4
MIN_SCORE = 0.30  # below this nothing relevant was retrieved -> don't even ask the LLM

SYSTEM = """You answer questions using ONLY the numbered source passages provided.
Rules:
- A rule that excludes or forbids something IS an answer (e.g. "international shipping is not available" answers "can you ship to Peru?").
- If the passages do not contain the answer, set answerable=false, say so briefly and return no citations. Do not guess or use outside knowledge.
- Every fact in the answer must be supported by a citation. Cite with the passage [id] and a short quote copied EXACTLY (verbatim, same language) from that passage.
- Do not put [ids] or page numbers inside the answer text; they go in citations.
- Answer in the same language as the question, concisely (1-4 sentences). Include concrete numbers, deadlines and conditions from the sources."""

NOT_FOUND = "No encontré esa información en los documentos. / I couldn't find that in the documents."


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    return re.sub(r"[\s\"'“”‘’«».,;:()]+", " ", s).strip()


def answer(question: str, index: Index, provider: str | None = None) -> Answer:
    hits = index.search(question, k=TOP_K)
    retrieved = [{"doc": c.doc, "page": c.page, "score": round(s, 3)} for c, s in hits]
    hits = [(c, s) for c, s in hits if s >= MIN_SCORE]
    if not hits:
        return Answer(answerable=False, answer=NOT_FOUND, citations=[], retrieved=retrieved)

    sources = "\n\n".join(f"[{c.id}] ({c.doc}, page {c.page})\n{c.text}" for c, _ in hits)
    llm = structured(SYSTEM, f"Question: {question}\n\n<sources>\n{sources}\n</sources>\n\nRead every passage before deciding. Question: {question}", LLMAnswer, provider)

    # Never trust a citation blindly: the quote must exist in a passage we actually gave the model.
    by_id = {c.id: c for c, _ in hits}
    citations, seen = [], set()
    for cit in llm.citations:
        chunk = by_id.get(cit.source_id)
        if chunk is None:
            continue  # model invented a source id
        verified = _norm(cit.quote) in _norm(chunk.text)
        key = (chunk.doc, chunk.page, cit.quote)
        if key not in seen:
            seen.add(key)
            citations.append(Citation(doc=chunk.doc, page=chunk.page, quote=cit.quote, verified=verified))

    answerable = llm.answerable and bool(citations)
    return Answer(
        answerable=answerable,
        answer=re.sub(r"\s*\[\d+\]", "", llm.answer) if answerable else NOT_FOUND,
        citations=citations if answerable else [],
        retrieved=retrieved,
    )
