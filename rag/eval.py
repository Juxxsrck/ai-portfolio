"""RAG eval: retrieval, citation and refusal quality on hand-written questions.

uv run python -m rag.eval              # default provider (ollama)
uv run python -m rag.eval --provider claude

Rows with an empty `doc` have no answer in the documents: the system must refuse.
"""
import argparse
import csv
import time
from pathlib import Path

from common.llm import model_name

from .service import TOP_K, answer
from .store import Index

DATA = Path(__file__).parent / "data" / "questions.csv"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default=None)
    args = ap.parse_args()

    index = Index.load()
    if not index.chunks:
        raise SystemExit("Empty index: run `uv run python -m rag.ingest` first")
    rows = list(csv.DictReader(DATA.open(encoding="utf-8")))
    pos = [r for r in rows if r["doc"]]
    neg = [r for r in rows if not r["doc"]]

    hit = answered = cited_ok = refused = n_cit = n_ver = 0
    t0 = time.time()
    for r in rows:
        a = answer(r["question"], index, args.provider)
        n_cit += len(a.citations)
        n_ver += sum(c.verified for c in a.citations)
        if r["doc"]:
            gold = (r["doc"], int(r["page"]))
            h = gold in {(x["doc"], x["page"]) for x in a.retrieved}
            c = gold in {(x.doc, x.page) for x in a.citations}
            hit += h
            answered += a.answerable
            cited_ok += c
            ok = h and a.answerable and c
        else:
            refused += not a.answerable
            ok = not a.answerable
        mark = "" if ok else "  <--"
        print(f"#{r['id']:>2} {'ans' if a.answerable else 'REF'} {r['question'][:60]:<60} | {a.answer[:70]}{mark}")

    n = len(rows)
    print(f"\nModel: {model_name(args.provider)}  |  {n} questions  |  {(time.time() - t0) / n:.1f}s/question")
    print(f"Retrieval hit@{TOP_K}:              {hit / len(pos):.0%}")
    print(f"Answered (answerable qs):     {answered / len(pos):.0%}")
    print(f"Cited the right page:         {cited_ok / len(pos):.0%}")
    print(f"Refused (unanswerable qs):    {refused / len(neg):.0%}")
    print(f"Quotes verified verbatim:     {n_ver / max(n_cit, 1):.0%}  ({n_ver}/{n_cit})")


if __name__ == "__main__":
    main()
