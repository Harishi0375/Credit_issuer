"""Retrieval evaluation: for each question and each search mode, did the top chunks
contain the right page, and the answer text itself?"""
import json
from collections import defaultdict
from datetime import datetime

from src import config
from src.retrieval.search import get_index

QUESTIONS = config.EVAL_DIR / "questions.json"
RESULTS_DIR = config.EVAL_DIR / "results"
MODES = ["keyword", "embedding", "hybrid"]


def evaluate_case(index, case: dict, mode: str) -> dict:
    results = index.search(case["question"], issuer=case["issuer"], mode=mode)
    pages = [r["page"] for r in results]
    text = " ".join(r["text"] for r in results)
    return {"id": case["id"], "type": case["type"], "mode": mode, "pages": pages,
            "page_hit": any(p in pages for p in case["expected_pages"]),
            "answer_hit": any(a.replace(",", "") in text.replace(",", "")
                              for a in case["accepted"])}


def main() -> None:
    cases = [c for c in json.loads(QUESTIONS.read_text()) if c["expected_pages"]]
    index = get_index()
    rows = [evaluate_case(index, case, mode) for case in cases for mode in MODES]

    print(f"\n{len(cases)} questions with a known page\n")
    print(f"{'mode':<10} {'page hit':>10} {'answer hit':>12}")
    for mode in MODES:
        r = [x for x in rows if x["mode"] == mode]
        print(f"{mode:<10} {sum(x['page_hit'] for x in r):>6}/{len(r):<3} "
              f"{sum(x['answer_hit'] for x in r):>8}/{len(r)}")

    by_type = defaultdict(list)
    for x in rows:
        if x["mode"] == "hybrid":
            by_type[x["type"]].append(x)
    print("\nhybrid, by question type:")
    for t, r in sorted(by_type.items()):
        print(f"  {t:<15} {sum(x['page_hit'] for x in r)}/{len(r)}")

    misses = [x for x in rows if x["mode"] == "hybrid" and not x["page_hit"]]
    for x in misses:
        print(f"  miss: case {x['id']} returned pages {x['pages']}")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"retrieval_{datetime.now():%Y%m%d_%H%M}.json"
    path.write_text(json.dumps(rows, indent=2))
    print(f"\nsaved {path}")


if __name__ == "__main__":
    main()