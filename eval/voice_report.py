"""Turn the voice test results into eval/VOICE_EVAL.md.

Run after recording:  .venv/bin/python eval/voice_report.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
import voice_eval  # noqa: E402

OUT = Path(__file__).resolve().parent / "VOICE_EVAL.md"
pct = lambda x: "–" if x is None else f"{x * 100:.1f}%"  # noqa: E731


def section(condition: str) -> list[str]:
    rows = voice_eval.load(condition)
    if not rows:
        return []
    s = voice_eval.summarise(rows)
    b, w = s.get("browser", {}), s.get("whisper", {})
    lines = [
        f"## {condition.capitalize()} room ({s['sentences']} sentences)",
        "",
        "| Metric | Browser (Chrome Web Speech) | Groq Whisper |",
        "|---|---|---|",
        f"| Word error rate (lower is better) | {pct(b.get('wer'))} | {pct(w.get('wer'))} |",
        f"| Key tech words heard right | {pct(b.get('term_accuracy'))} | {pct(w.get('term_accuracy'))} |",
        f"| Perfect sentences | {b.get('perfect_sentences', '–')} | {w.get('perfect_sentences', '–')} |",
        f"| Median wait after speaking stops | {b.get('median_ms', '–')} ms | {w.get('median_ms', '–')} ms |",
    ]
    for g in sorted(set(b.get("wer_by_group", {})) | set(w.get("wer_by_group", {}))):
        lines.append(f"| WER: {g} | {pct(b.get('wer_by_group', {}).get(g))} | {pct(w.get('wer_by_group', {}).get(g))} |")
    lines += [
        "",
        f"Missed tech words. Browser: {', '.join(b.get('missed_terms', [])) or 'none'}. "
        f"Whisper: {', '.join(w.get('missed_terms', [])) or 'none'}.",
        "",
        "Worst sentences:",
        "",
    ]
    worst = sorted(rows, key=lambda r: -(r.get("browser", {}).get("wer", 0) + r.get("whisper", {}).get("wer", 0)))[:5]
    for r in worst:
        ref = voice_eval.BY_ID[r["id"]]["text"]
        lines.append(f"- #{r['id']} *{ref}*")
        for e in ("browser", "whisper"):
            if r.get(e):
                lines.append(f"  - {e}: \"{r[e]['text']}\" (WER {pct(r[e]['wer'])})")
    return lines + [""]


def main():
    body = []
    for condition in ("quiet", "noisy"):
        body += section(condition)
    if not body:
        sys.exit("No results yet. Record sentences in the app's Voice test tab first.")
    head = [
        "# Voice engine evaluation",
        "",
        "Same speaker, same 30 interview sentences (GenAI, DSA, SQL, HR, project facts, long questions; "
        "76 key tech terms). Each sentence was read once and BOTH engines heard the same speech at the same time, "
        "so neither got an easier take. Scores: word error rate (edit distance on normalised words) and "
        "key-term accuracy (exact tech words, e.g. QLoRA, GROUP BY). Whisper gets a short vocabulary hint "
        "of tech words; the browser engine cannot take one.",
        "",
    ]
    OUT.write_text("\n".join(head + body), encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
