# Eval report: v2 (2026-12-14, 30 questions, 20 s between questions)

Measured on the real answer path (classify, retrieve top 3 from FAISS, Groq streaming),
run from an 8 GB M2 Mac over home internet. Time to first word = question in to first text out.

## Latency

| | median | p90 | max |
|---|---|---|---|
| Time to first word | 646 ms | 811 ms | 1659 ms |
| Full answer | 1032 ms | 1437 ms | 2233 ms |
| Retrieval (embed + FAISS) | 18 ms | 22 ms | 41 ms |

Under the 2 s target: **30/30** questions.

| Type | questions | median first word |
|---|---|---|
| hr | 8 | 691 ms |
| genai | 13 | 638 ms |
| dsa | 5 | 650 ms |
| sql | 4 | 604 ms |

## Automatic checks

- Classifier picked the right type: **30/30**
- Right note section in the top 3 (HR + GenAI questions): **20/21**
- Answer contains the expected key facts: **24/30**

## Misses

| id | question | problem |
|---|---|---|
| 1 | Tell me about yourself. | missing: MCA, Tata Steel |
| 8 | How do you handle pressure and conflict? | right note not retrieved; missing: farmer |
| 14 | How do you stop an LLM from hallucinating? | missing: 0.70 |
| 15 | How did you evaluate your fine-tuned model? | missing: 62%, 82% |
| 18 | How do you handle class imbalance in a classification problem? | missing: 1.57% |
| 24 | Check whether a string is a palindrome. | missing: def  |

## Human grading

Fill the grade column in `grading_sheet.csv` (correct / partial / wrong / harmful).
A script can check numbers and keywords; only a person can say whether the answer is right.
