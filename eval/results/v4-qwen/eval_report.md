# Eval report: v4-qwen (2026-12-15, 30 questions, 20 s between questions)

Measured on the real answer path (classify, retrieve top 3 from FAISS, Groq streaming),
run from an 8 GB M2 Mac over home internet. Time to first word = question in to first text out.

## Latency

| | median | p90 | max |
|---|---|---|---|
| Time to first word | 376 ms | 569 ms | 1386 ms |
| Full answer | 692 ms | 964 ms | 1731 ms |
| Retrieval (embed + FAISS) | 15 ms | 20 ms | 21 ms |

Under the 2 s target: **30/30** questions.

| Type | questions | median first word |
|---|---|---|
| hr | 8 | 371 ms |
| genai | 13 | 427 ms |
| dsa | 5 | 394 ms |
| sql | 4 | 347 ms |

## Automatic checks

- Classifier picked the right type: **30/30**
- Right note section in the top 3 (HR + GenAI questions): **21/21**
- Answer contains the expected key facts: **28/30**

## Misses

| id | question | problem |
|---|---|---|
| 1 | Tell me about yourself. | missing: Tata Steel |
| 14 | How do you stop an LLM from hallucinating? | missing: 0.70 |

## Human grading

Fill the grade column in `grading_sheet.csv` (correct / partial / wrong / harmful).
A script can check numbers and keywords; only a person can say whether the answer is right.
