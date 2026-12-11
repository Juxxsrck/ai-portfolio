"""Index every PDF in a folder.  uv run python -m rag.ingest [folder]"""
import sys
import time
from pathlib import Path

from .store import Index

DEFAULT_DOCS = Path(__file__).parent / "data" / "docs"


def main() -> None:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DOCS
    index = Index.load()
    for pdf in sorted(folder.glob("*.pdf")):
        t0 = time.time()
        n = index.add_pdf(pdf)
        print(f"{pdf.name}: {n} chunks in {time.time() - t0:.1f}s")
    index.save()
    print(f"Index: {len(index.chunks)} chunks from {len(index.docs)} documents")


if __name__ == "__main__":
    main()
