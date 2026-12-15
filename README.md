# Interview Assistant

Speak or type an interview question and get a short, interview-style answer that streams in live,
personalised from my own resume, project notes and any files I upload (RAG). Answers adapt to the question
type: coding/DSA (working code + Big-O + edge cases), SQL, GenAI/ML, HR (STAR stories).
Works on a phone, laptop or desktop browser.

Built only with free tools; the server runs on an 8 GB M2 MacBook Air.

**Live:** https://interview-assistant-4w1w.onrender.com (PIN-locked; free plan, so the first visit after 15 idle minutes takes about a minute)

## Run it (one command)

```bash
./run.sh
```

First run: it creates `.env`, installs Python and Node packages, builds the page, indexes `data/`, starts the
server and opens http://127.0.0.1:8000. Later runs start in a few seconds.

**One-time setup:** open `.env` and fill in:
- `GROQ_API_KEY=`: a free key from https://console.groq.com/keys
- `APP_PIN=`: any PIN of at least 4 digits (locks the app)

The key stays on your Mac (`.env` is in `.gitignore`).

### On your phone

```bash
./run.sh --phone
```

This also starts a free Cloudflare tunnel and prints an https link plus a QR code. Scan it with the phone camera
and enter your PIN. (Phones only allow the microphone on https pages, which is why a tunnel is used. The link is
new each run and stops working when you press Ctrl+C. A fresh link can take about a minute to come online.)

Needs: Python 3.11+, Node 18+, and `cloudflared` for phone mode (`brew install cloudflared`).

### Install it as an app

Open the app's https link (the Render link, or the `--phone` tunnel) and:
- **Android (Chrome):** menu (three dots) > **Add to Home screen** / **Install app**
- **iPhone (Safari):** Share button > **Add to Home Screen**
- **Laptop (Chrome / Edge):** the install icon at the right end of the address bar

It then opens full-screen from its own icon. A small service worker keeps the app's page and icons cached, so it
opens instantly even while the free server is waking up; questions and answers always go to the server.

### Projects (like Claude Projects)

The **Projects** tab holds one project per interview: its own files (job description, company notes, a tailored
resume) and instructions ("RAG-heavy role, keep answers under 60 words"). Pick a project from the menu at the top
and answers use its files on top of your own notes and follow its instructions.

Your browser keeps the real copy of each project; the server keeps a working copy (file text cut into chunks plus
their embeddings) in memory. When the free server restarts and forgets, it answers `409` and the app re-sends the
project automatically, so nothing is lost. The chosen project is sent as soon as you pick it, so the first
question does not wait for its files to be embedded.

### Hosted on Render (always-on link)

The repo has a `Dockerfile` and a `render.yaml`. On Render: **New -> Blueprint**, pick this repo, then paste
`GROQ_API_KEY` and `APP_PIN` when asked. The image builds the React page, downloads the embedding model and
builds the FAISS index at build time, so the first visitor does not wait.

On a hosted server the app refuses every request until `APP_PIN` is set (it would otherwise spend the Groq
quota of whoever deployed it). Wrong PINs are limited: 5 per address and 30 in total per 15 minutes, so use a
PIN of 6 or more digits. The free plan sleeps after 15 idle minutes; the first visit after that takes about a
minute. Uploaded files are lost when the server restarts.

## Features

| Feature | How |
|---|---|
| Voice questions | Browser speech recognition shows words live; 1.8 s of silence = question finished, auto-sent. Browsers without it (Firefox) record audio → Groq Whisper. |
| Personal answers (RAG) | Top-3 note chunks from FAISS + my profile go into every prompt; the prompt forbids inventing numbers or projects. |
| Projects | One per interview: its own files (job description, company notes) and instructions; pick it from the top menu. Its top-2 chunks join the top-3 from my notes. |
| Upload your files | Into a project, or "Files for every project": PDF / Markdown / text up to 5 MB, chunked and indexed immediately. |
| Saved (like Claude artifacts) | ☆ Save any answer; **New document** writes a cheat sheet for the job, a cover letter, 10 likely questions or anything you ask, from your notes and the project's files. Open, edit, copy or download (.md); kept on the device, filed under the project. |
| Never stuck on a limit | If the fast model hits Groq's free limit (Qwen: 100 requests a day), the same question goes to gpt-oss-120b automatically. |
| Installable app | Web app manifest, icons and a service worker: Add to Home Screen on Android / iPhone, install on desktop. |
| Fast and accurate | Qwen3.8 27B on Groq with thinking switched off: first words in ~0.4 s, 28/30 key facts, no invented numbers in the 30-question eval. Temperature 0.2, short thinking (`reasoning_effort=low`). |
| Follow-ups | Last 3 Q&As are sent along, so "can you optimise it?" works. Toggle off for a new topic. |
| History | Past answers stay on the device (browser storage), with copy and clear. |
| Stop | Cancel an answer mid-stream. |
| PIN lock | Every API call needs the PIN when `APP_PIN` is set (constant-time check). Phone mode refuses to start without one. |

## Architecture

```
 Browser (React, phone or laptop)            FastAPI backend (Python, on the Mac)
 ┌──────────────────────┐                 ┌───────────────────────────────────────────────┐
 │ 🎤 speech → text      │ POST /api/answer│ 1. classify.py  keyword rules → dsa/sql/genai/hr│
 │ (or audio →  ─────────┼──► /transcribe  │ 2. rag.py       embed question (bge-small, local)│
 │  Groq Whisper)        │                 │                 FAISS → top-3 chunks + profile   │
 │ question + last 3 Q&A ├────────────────►│ 3. prompts.py   rules + style for the type       │
 │                       │◄─ streamed text │ 4. llm.py       Groq Qwen3.8 27B, stream=True     │
 │ answer card (live)    │  type, sources  │                                                   │
 │ My files: upload      ├──► /api/files ─►│ save to data/uploads → re-chunk → rebuild index  │
 └──────────────────────┘                 └───────────────────────────────────────────────┘
        ▲  https (phone mode)                          ▲
        └──── Cloudflare quick tunnel ─────────────────┘   every /api call checks X-App-Pin
```

| Part | File | What it does |
|---|---|---|
| Notes | `data/*.md`, `data/uploads/` | My resume, projects, HR stories, plus uploaded files. |
| Indexing | `backend/ingest.py`, `rag.py` | `.md` notes split per `## heading`; uploads split into 900-character pieces with 150 overlap. Embedded with BAAI/bge-small-en-v1.5 (fastembed/ONNX on CPU) into a FAISS index. |
| Retrieval | `rag.py` | Question embedded with bge's query prefix, top 3 by cosine similarity, profile always added. |
| Question type | `classify.py` | Keyword hits per type; most hits wins, else "general". |
| Prompt | `prompts.py` | One-line answer, 2-4 bullets, one example from my notes; per-type style. |
| LLM + voice | `llm.py` | Groq chat (streamed) and Groq Whisper transcription; friendly errors for key / rate limits. |
| API | `main.py` | `/api/answer` (streaming), `/api/transcribe`, `/api/files` (list / upload / delete), PIN check, serves the React build. |
| Phone link | `run.sh --phone`, `backend/phone_link.py` | Starts `cloudflared`, prints the https link as a QR code. |
| UI | `frontend/src/App.jsx`, `voice.js` | Mobile-first layout, mic, streaming, history, files tab, PIN screen. |

### Design choices

- **Groq over a local LLM:** a big model on 8 GB RAM would swap and be slow; Groq's free tier answers in well under a second.
  Embeddings stay local because they are small and private.
- **Model choice:** Groq dropped its Llama chat models in 2026. gpt-oss-120b was accurate but always "thinks" before its first word (median 0.73 s). Qwen3.8 27B can skip thinking: median 0.38 s, and in the same 30-question test it got more key facts right (28/30 vs 25/30) with no invented numbers, so it is now the default. Both names are in `.env`.
- **Browser speech first, Whisper fallback:** browser recognition is free and shows words live; Whisper covers browsers without it.
- **Silence = end of question:** simple, explainable question-end detection (1.8 s).
- **FAISS `IndexFlatIP` (exact search):** tens of chunks, so exact search is instant.
- **Tunnel instead of hosting:** free, https, and the data never leaves my Mac except the prompt sent to Groq.
- **Headers for metadata:** question type and sources arrive before the first word.

## Limits (honest)

- The LLM can still be wrong; the app shows which notes it used so answers can be checked.
- Free Groq limits apply (requests per minute/day); the app shows a friendly message when hit.
- Phone mode needs the Mac to stay awake and online (or use the Render link).

## Personalise it

Add files in the **My files** tab, or edit `.md` files in `data/` (use `## ` headings; put interviewer-style words in
the heading, e.g. `## Strengths (why should we hire you)`). Rewrite `data/hr_stories.md` in your own words.

## Dev mode (hot reload)

```bash
.venv/bin/uvicorn main:app --app-dir backend --reload --port 8000
```

```bash
cd frontend && npm run dev
```

Then open http://localhost:5173 (Vite forwards `/api` to port 8000).

## Evaluation

30 interview questions run through the real answer path (`eval/run_eval.py`), see [eval/RESULTS.md](eval/RESULTS.md):

| | v1 baseline | v2 after fixes |
|---|---|---|
| Median time to first word | 710 ms | 646 ms |
| Questions under 2 s | 29/30 | 30/30 |
| Classifier picked the right type | 26/30 | 30/30 |
| Right note in the top 3 | 17/21 | 20/21 |

Then with my own HR answers (v3, gpt-oss-120b) and after switching to Qwen with thinking off (v4):

| | v3 gpt-oss-120b | v4 Qwen3.8 27B | v5 final (+ team-credit rule) |
|---|---|---|---|
| Median time to first word | 734 ms | 376 ms | **373 ms** |
| Slowest first word | 1609 ms | 1386 ms | **839 ms** |
| Full answer (median) | 1104 ms | 692 ms | **680 ms** |
| Right note in the top 3 | 21/21 | 21/21 | **21/21** |
| Answer contains the expected key facts | 25/30 | 28/30 | **27/30** |
| Numbers not found in my notes (invented) | 0 | 0 | **0** |
| "I built the HDFC assistant" (it was a team of two) | - | yes, in a live test | **0** |

Retrieval uses FAISS plus a small re-ranking step (bonus for question words found in a note's heading).
Speed: one Groq client is reused for every question (a new one opens a new secure connection each time), and
the embedding model and the Groq connection are warmed up when the server starts.

## Roadmap

- Hand-grade the answers in `eval/results/*/grading_sheet.csv` (like my HDFC two-grader review)
- A fresh set of questions the fixes were not tuned on
- LLM-based classifier

This is a normal, visible app for mock-interview practice and for demoing to interviewers. It has no
hidden-window, screen-share-evasion or proctoring-evasion features.
