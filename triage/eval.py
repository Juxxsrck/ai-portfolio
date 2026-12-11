"""Accuracy eval against hand-labeled tickets.

uv run python -m triage.eval              # default provider (ollama)
uv run python -m triage.eval --provider claude
"""
import argparse
import csv
import time
from pathlib import Path

from common.llm import model_name

from .schema import TicketIn
from .service import triage

DATA = Path(__file__).parent / "data" / "labeled_tickets.csv"
URG = ["low", "medium", "high", "critical"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default=None)
    args = ap.parse_args()

    rows = list(csv.DictReader(DATA.open(encoding="utf-8")))
    cat_ok = urg_ok = urg_near = 0
    t0 = time.time()
    for r in rows:
        res = triage(TicketIn(text=r["text"]), args.provider)
        c, u = res.category.value, res.urgency.value
        cat_ok += c == r["category"]
        urg_ok += u == r["urgency"]
        urg_near += abs(URG.index(u) - URG.index(r["urgency"])) <= 1
        flag = "" if (c == r["category"] and u == r["urgency"]) else "  <-- "
        print(f"#{r['id']:>2} cat={c:<9} (exp {r['category']:<9}) urg={u:<8} (exp {r['urgency']}){flag}")

    n = len(rows)
    dt = time.time() - t0
    print(f"\nModel: {model_name(args.provider)}  |  {n} tickets  |  {dt / n:.1f}s/ticket")
    print(f"Category accuracy:        {cat_ok / n:.0%}")
    print(f"Urgency exact accuracy:   {urg_ok / n:.0%}")
    print(f"Urgency within one level: {urg_near / n:.0%}")


if __name__ == "__main__":
    main()
