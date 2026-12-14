"""Score the two voice engines against the sentences you read out.

Two scores per engine (like the HDFC project: one automatic metric plus one
that checks the words that really matter):

1. WER (Word Error Rate) = (substituted + deleted + inserted words) / words in
   the reference. 0.00 = perfect, 0.10 = 1 word in 10 wrong. Computed with the
   classic edit-distance table (dynamic programming), on words instead of letters.
2. Key-term accuracy = share of tech terms ("QLoRA", "GROUP BY") heard exactly.
   One wrong tech word can ruin an answer even when WER looks small.

Before comparing, both texts are normalised so formatting does not count as a
mistake: lower case, hyphens -> spaces, punctuation removed, "four" -> "4".
"""
import json
import re
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent.parent
SENTENCES = json.loads((ROOT / "eval" / "voice_sentences.json").read_text(encoding="utf-8"))
BY_ID = {s["id"]: s for s in SENTENCES}
RESULTS = ROOT / "eval" / "results" / "voice_results.jsonl"

NUMBER_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
}


def normalise(text: str) -> list[str]:
    text = text.lower().replace("-", " ")
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", text)       # drop dots, keep 3.2
    text = re.sub(r"[^\w\s.]", " ", text)                  # drop other punctuation
    return [NUMBER_WORDS.get(w, w) for w in text.split()]


def word_errors(ref: list[str], hyp: list[str]) -> int:
    """Edit distance on words. d[i][j] = fewest edits to turn ref[:i] into hyp[:j]."""
    d = [[0] * (len(hyp) + 1) for _ in range(len(ref) + 1)]
    for i in range(len(ref) + 1):
        d[i][0] = i                      # delete everything
    for j in range(len(hyp) + 1):
        d[0][j] = j                      # insert everything
    for i in range(1, len(ref) + 1):
        for j in range(1, len(hyp) + 1):
            same = ref[i - 1] == hyp[j - 1]
            d[i][j] = min(
                d[i - 1][j] + 1,                      # deletion
                d[i][j - 1] + 1,                      # insertion
                d[i - 1][j - 1] + (0 if same else 1),  # match / substitution
            )
    return d[len(ref)][len(hyp)]


def term_hits(terms: list[str], hyp: str) -> list[bool]:
    words = " " + " ".join(normalise(hyp)) + " "
    return [(" " + " ".join(normalise(t)) + " ") in words for t in terms]


def score(sentence_id: int, hyp: str) -> dict:
    s = BY_ID[sentence_id]
    ref = normalise(s["text"])
    errors = word_errors(ref, normalise(hyp))
    hits = term_hits(s["terms"], hyp)
    return {
        "wer": round(errors / len(ref), 4),
        "errors": errors,
        "words": len(ref),
        "terms_hit": sum(hits),
        "terms_total": len(hits),
        "missed_terms": [t for t, ok in zip(s["terms"], hits) if not ok],
    }


def save(row: dict) -> None:
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    with RESULTS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load(condition: str | None = None) -> list[dict]:
    if not RESULTS.exists():
        return []
    rows = [json.loads(line) for line in RESULTS.read_text(encoding="utf-8").splitlines() if line.strip()]
    # If a sentence was recorded again, keep only the latest take.
    latest = {(r["condition"], r["id"]): r for r in rows}
    return [r for r in latest.values() if condition in (None, r["condition"])]


def summarise(rows: list[dict]) -> dict:
    """Corpus WER = all errors / all words (fairer than averaging per sentence,
    because long sentences count more)."""
    out = {"sentences": len(rows)}
    for engine in ("browser", "whisper"):
        done = [r for r in rows if r.get(engine)]
        if not done:
            continue
        errors = sum(r[engine]["errors"] for r in done)
        words = sum(r[engine]["words"] for r in done)
        hit = sum(r[engine]["terms_hit"] for r in done)
        total = sum(r[engine]["terms_total"] for r in done)
        ms = [r[engine]["ms"] for r in done if r[engine].get("ms") is not None]
        groups = {}
        for g in sorted({r["group"] for r in done}):
            gr = [r for r in done if r["group"] == g]
            groups[g] = round(sum(r[engine]["errors"] for r in gr) / sum(r[engine]["words"] for r in gr), 4)
        out[engine] = {
            "wer": round(errors / words, 4),
            "perfect_sentences": sum(r[engine]["errors"] == 0 for r in done),
            "term_accuracy": round(hit / total, 4) if total else None,
            "median_ms": round(median(ms)) if ms else None,
            "mean_ms": round(mean(ms)) if ms else None,
            "wer_by_group": groups,
            "missed_terms": sorted({t for r in done for t in r[engine]["missed_terms"]}),
        }
    return out
