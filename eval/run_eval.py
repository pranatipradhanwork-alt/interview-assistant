"""Run the 30-question eval: latency + automatic checks + a sheet for hand grading.

Plain words: for each question we time every step of the real answer path
(classify -> retrieve -> Groq streams the answer) and check three things a
script can check:
  - type_ok:   did the keyword classifier pick the right question type?
  - source_ok: was the right note section in the top 3 retrieved?
  - must_ok:   does the answer contain the key facts (numbers, terms) it should?
Whether the answer is actually GOOD is a human call, so it also writes
results/grading_sheet.csv with an empty "grade" column for me to fill
(correct / partial / wrong / harmful), like the HDFC two-grader review.

Run:  .venv/bin/python eval/run_eval.py v1     (needs GROQ_API_KEY in .env;
      results go to eval/results/v1/, ~12 minutes with the 20 s pause)
"""
import csv
import os
import json
import statistics
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from classify import classify  # noqa: E402
from llm import pick_model, stream_answer  # noqa: E402
from prompts import build_system_prompt  # noqa: E402
from rag import Retriever  # noqa: E402

QUESTIONS = json.loads((ROOT / "eval" / "questions.json").read_text())
LIMIT_MSG = "Free-tier limit"
# Seconds between questions. A real interview asks about one question a minute;
# firing 30 questions back to back hits Groq's free tokens-per-minute limit and
# the SDK quietly waits ~6 s and retries, which is not what a user would feel.
PAUSE = float(os.getenv("EVAL_PAUSE", "20"))
LABEL = sys.argv[1] if len(sys.argv) > 1 else "latest"
OUT = ROOT / "eval" / "results" / LABEL


def plain(text: str) -> str:
    """Models write narrow no-break spaces and non-breaking hyphens (O(log\u202fn),
    4\u2011bit); turn them into normal ones before checking for key facts."""
    for odd, normal in (("\u202f", " "), ("\u00a0", " "), ("\u2011", "-"), ("\u2013", "-")):
        text = text.replace(odd, normal)
    return text.lower()


def ask(retriever: Retriever, q: str) -> dict:
    t0 = time.perf_counter()
    kind = classify(q)
    t1 = time.perf_counter()
    chunks = retriever.search(q, k=3)
    t2 = time.perf_counter()
    prompt = build_system_prompt(kind, chunks)
    first, parts = None, []
    for piece in stream_answer(prompt, q, kind):
        if first is None:
            first = time.perf_counter()
        parts.append(piece)
    t3 = time.perf_counter()
    return {
        "kind": kind,
        "sources": [c["source"] for c in chunks],
        "answer": "".join(parts),
        "classify_ms": (t1 - t0) * 1000,
        "retrieve_ms": (t2 - t1) * 1000,
        # time to first word = what the user feels: from question in to first text out
        "ttfw_ms": ((first or t3) - t0) * 1000,
        "total_ms": (t3 - t0) * 1000,
    }


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, round(p / 100 * (len(values) - 1)))]


def main():
    retriever = Retriever()
    retriever.search("warm up", k=1)  # loads the embedding model once, not timed
    rows = []
    for item in QUESTIONS:
        for attempt in range(4):
            r = ask(retriever, item["question"])
            if not r["answer"].startswith(LIMIT_MSG):
                break
            print(f"  rate limit, waiting 30 s (try {attempt + 1})")
            time.sleep(30)
        else:
            # Still limited after 2 minutes = the free DAILY limit. Scoring "limit
            # reached" messages would make the app look broken, so stop instead.
            sys.exit(f"Groq daily limit reached at question {item['id']}. Run again tomorrow.")
        text = plain(r["answer"])
        row = {
            "id": item["id"],
            "question": item["question"],
            "expected_type": item["type"],
            "got_type": r["kind"],
            "type_ok": r["kind"] == item["type"],
            "source_ok": (not item["source"]) or any(s.startswith(item["source"]) for s in r["sources"]),
            "must_ok": all(m.lower() in text for m in item["must"]),
            "missing": ", ".join(m for m in item["must"] if m.lower() not in text),
            "model": pick_model(r["kind"]),
            "classify_ms": round(r["classify_ms"], 1),
            "retrieve_ms": round(r["retrieve_ms"], 1),
            "ttfw_ms": round(r["ttfw_ms"]),
            "total_ms": round(r["total_ms"]),
            "sources": " | ".join(r["sources"]),
            "answer": r["answer"],
        }
        rows.append(row)
        print(f"{row['id']:>2} {row['got_type']:<7} first word {row['ttfw_ms']:>5} ms  "
              f"total {row['total_ms']:>5} ms  type {'ok' if row['type_ok'] else 'X '}  "
              f"source {'ok' if row['source_ok'] else 'X '}  facts {'ok' if row['must_ok'] else 'X ' + row['missing']}")
        time.sleep(PAUSE)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "eval_results.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    with open(OUT / "grading_sheet.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "type", "answer", "grade (correct/partial/wrong/harmful)", "note"])
        for row in rows:
            w.writerow([row["id"], row["question"], row["got_type"], row["answer"], "", ""])
    write_report(rows)


def write_report(rows):
    ttfw = [r["ttfw_ms"] for r in rows]
    total = [r["total_ms"] for r in rows]
    n = len(rows)
    lines = [
        f"# Eval report: {LABEL} ({date.today().isoformat()}, {n} questions, {PAUSE:.0f} s between questions)",
        "",
        "Measured on the real answer path (classify, retrieve top 3 from FAISS, Groq streaming),",
        "run from an 8 GB M2 Mac over home internet. Time to first word = question in to first text out.",
        "",
        "## Latency",
        "",
        "| | median | p90 | max |",
        "|---|---|---|---|",
        f"| Time to first word | {statistics.median(ttfw):.0f} ms | {pct(ttfw, 90):.0f} ms | {max(ttfw):.0f} ms |",
        f"| Full answer | {statistics.median(total):.0f} ms | {pct(total, 90):.0f} ms | {max(total):.0f} ms |",
        f"| Retrieval (embed + FAISS) | {statistics.median(r['retrieve_ms'] for r in rows):.0f} ms | "
        f"{pct([r['retrieve_ms'] for r in rows], 90):.0f} ms | {max(r['retrieve_ms'] for r in rows):.0f} ms |",
        "",
        f"Under the 2 s target: **{sum(t < 2000 for t in ttfw)}/{n}** questions.",
        "",
        "| Type | questions | median first word |",
        "|---|---|---|",
    ]
    for kind in ("hr", "genai", "dsa", "sql"):
        sub = [r["ttfw_ms"] for r in rows if r["expected_type"] == kind]
        if sub:
            lines.append(f"| {kind} | {len(sub)} | {statistics.median(sub):.0f} ms |")
    with_src = [r for r in rows if r["expected_type"] in ("hr", "genai")]
    lines += [
        "",
        "## Automatic checks",
        "",
        f"- Classifier picked the right type: **{sum(r['type_ok'] for r in rows)}/{n}**",
        f"- Right note section in the top 3 (HR + GenAI questions): **{sum(r['source_ok'] for r in with_src)}/{len(with_src)}**",
        f"- Answer contains the expected key facts: **{sum(r['must_ok'] for r in rows)}/{n}**",
        "",
        "## Misses",
        "",
        "| id | question | problem |",
        "|---|---|---|",
    ]
    for r in rows:
        problems = []
        if not r["type_ok"]:
            problems.append(f"classified as {r['got_type']}, expected {r['expected_type']}")
        if not r["source_ok"]:
            problems.append("right note not retrieved")
        if not r["must_ok"]:
            problems.append(f"missing: {r['missing']}")
        if problems:
            lines.append(f"| {r['id']} | {r['question']} | {'; '.join(problems)} |")
    lines += [
        "",
        "## Human grading",
        "",
        "Fill the grade column in `grading_sheet.csv` (correct / partial / wrong / harmful).",
        "A script can check numbers and keywords; only a person can say whether the answer is right.",
    ]
    (OUT / "eval_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:20]))


if __name__ == "__main__":
    main()
