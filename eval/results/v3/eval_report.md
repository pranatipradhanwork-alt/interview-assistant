# Eval report: v3 (2026-12-15, 30 questions, 20 s between questions)

Measured on the real answer path (classify, retrieve top 3 from FAISS, Groq streaming),
run from an 8 GB M2 Mac over home internet. Time to first word = question in to first text out.

## Latency

| | median | p90 | max |
|---|---|---|---|
| Time to first word | 734 ms | 1026 ms | 1609 ms |
| Full answer | 1104 ms | 1445 ms | 2101 ms |
| Retrieval (embed + FAISS) | 15 ms | 20 ms | 46 ms |

Under the 2 s target: **30/30** questions.

| Type | questions | median first word |
|---|---|---|
| hr | 8 | 798 ms |
| genai | 13 | 701 ms |
| dsa | 5 | 561 ms |
| sql | 4 | 902 ms |

## Automatic checks

- Classifier picked the right type: **30/30**
- Right note section in the top 3 (HR + GenAI questions): **21/21**
- Answer contains the expected key facts: **25/30**

## Misses

| id | question | problem |
|---|---|---|
| 2 | What are your strengths? | missing: 62%, 82% |
| 14 | How do you stop an LLM from hallucinating? | missing: 0.70 |
| 15 | How did you evaluate your fine-tuned model? | missing: 62%, 82% |
| 18 | How do you handle class imbalance in a classification problem? | missing: 1.57% |
| 22 | Write a function to reverse a linked list. | missing: def , O(n) |

## Human grading

Fill the grade column in `grading_sheet.csv` (correct / partial / wrong / harmful).
A script can check numbers and keywords; only a person can say whether the answer is right.
