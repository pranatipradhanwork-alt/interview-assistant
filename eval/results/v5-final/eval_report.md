# Eval report: v5-final (2026-12-15, 30 questions, 20 s between questions)

Measured on the real answer path (classify, retrieve top 3 from FAISS, Groq streaming),
run from an 8 GB M2 Mac over home internet. Time to first word = question in to first text out.

## Latency

| | median | p90 | max |
|---|---|---|---|
| Time to first word | 373 ms | 532 ms | 839 ms |
| Full answer | 680 ms | 915 ms | 1208 ms |
| Retrieval (embed + FAISS) | 15 ms | 17 ms | 22 ms |

Under the 2 s target: **30/30** questions.

| Type | questions | median first word |
|---|---|---|
| hr | 8 | 403 ms |
| genai | 13 | 368 ms |
| dsa | 5 | 410 ms |
| sql | 4 | 362 ms |

## Automatic checks

- Classifier picked the right type: **30/30**
- Right note section in the top 3 (HR + GenAI questions): **21/21**
- Answer contains the expected key facts: **27/30**

## Misses

| id | question | problem |
|---|---|---|
| 1 | Tell me about yourself. | missing: Tata Steel |
| 7 | Why should we hire you? | missing: 36 |
| 14 | How do you stop an LLM from hallucinating? | missing: 0.70 |

## Human grading

Fill the grade column in `grading_sheet.csv` (correct / partial / wrong / harmful).
A script can check numbers and keywords; only a person can say whether the answer is right.
