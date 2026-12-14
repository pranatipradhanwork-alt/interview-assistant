# Eval results

30 interview questions (8 HR, 13 GenAI/ML, 5 DSA, 4 SQL) in `questions.json`, run through the real answer path
with `run_eval.py`, 20 s apart (about the pace of a real interview). Each run saves a report, every answer and
a grading sheet for a person to fill in, in `results/<run>/`.

| | v1 baseline | v2 after fixes |
|---|---|---|
| Median time to first word | 710 ms | **646 ms** |
| Questions under 2 s | 29/30 | **30/30** |
| Classifier picked the right type | 26/30 | **30/30** |
| Right note in the top 3 (HR + GenAI) | 17/21 | **20/21** |
| Answer contains the expected key facts | 23/30 | **24/30** |

## What changed between v1 and v2

- **Classifier:** added missing keywords ("vector database" was going to SQL because of "database"; "epoch",
  "substring", "project" were not listed at all).
- **Headings:** interviewer words added to note headings, e.g. `## Flight price regression (data leakage
  example: a score that was too good)`. The small embedding model matches questions to headings much better
  when they share words.

## After v2

- The HR notes were replaced with my own answers (14 sections instead of 6). With more HR sections competing,
  "Tell me about a time you worked in a team" started matching "Tell me about yourself". Fix: **re-ranking**:
  FAISS returns the 8 closest sections, then each gets +0.03 for every question word that also appears in its
  heading. Retrieval check after this (no LLM needed): **20/21**.
- Question 8 ("pressure and conflict") now expects my teamwork disagreement story instead of the resume job.
- A full v3 run with the new notes hit Groq's free **daily** token limit (the third full run that day), so it
  was discarded; the script now stops when the daily limit is hit instead of scoring "limit reached" messages.

## Honest limits

- The checks are automatic (keywords and numbers). Whether an answer is actually good needs a person: fill the
  grade column in `grading_sheet.csv`.
- The fixes were made after looking at these same 30 questions, so the v2 scores are optimistic. New questions
  would be a fairer test.
- Latency is from one Mac on home internet; Groq's free tier adds a ~6 s wait when questions come faster than
  about one every 10-20 s.
