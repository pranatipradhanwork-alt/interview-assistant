# Eval report: v1 (2026-12-14, 30 questions, 20 s between questions)

Measured on the real answer path (classify, retrieve top 3 from FAISS, Groq streaming),
run from an 8 GB M2 Mac over home internet. Time to first word = question in to first text out.

## Latency

| | median | p90 | max |
|---|---|---|---|
| Time to first word | 710 ms | 1123 ms | 2321 ms |
| Full answer | 1101 ms | 2052 ms | 2858 ms |
| Retrieval (embed + FAISS) | 21 ms | 42 ms | 57 ms |

Under the 2 s target: **29/30** questions.

| Type | questions | median first word |
|---|---|---|
| hr | 8 | 774 ms |
| genai | 13 | 722 ms |
| dsa | 5 | 684 ms |
| sql | 4 | 750 ms |

## Automatic checks

- Classifier picked the right type: **26/30**
- Right note section in the top 3 (HR + GenAI questions): **17/21**
- Answer contains the expected key facts: **23/30**

## Misses

| id | question | problem |
|---|---|---|
| 4 | Tell me about a time you worked in a team. | right note not retrieved; missing: 0.51, 0.91 |
| 8 | How do you handle pressure and conflict? | right note not retrieved |
| 13 | Why did you not use a vector database in the HDFC project? | classified as sql, expected genai |
| 14 | How do you stop an LLM from hallucinating? | missing: 0.70 |
| 15 | How did you evaluate your fine-tuned model? | missing: 62%, 82% |
| 17 | Why did one epoch beat three epochs? | classified as general, expected genai |
| 18 | How do you handle class imbalance in a classification problem? | missing: 1.57% |
| 19 | What is data leakage? Give an example. | right note not retrieved; missing: 1.000 |
| 20 | What is model drift and how do you monitor it? | right note not retrieved; missing: PSI |
| 21 | How does this interview assistant work? | classified as general, expected genai |
| 25 | Find the length of the longest substring without repeating characters. | classified as general, expected dsa; missing: def  |

## Human grading

Fill the grade column in `grading_sheet.csv` (correct / partial / wrong / harmful).
A script can check numbers and keywords; only a person can say whether the answer is right.
