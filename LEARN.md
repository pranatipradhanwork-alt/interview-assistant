# Learn this project, one part at a time

Read one part, then do its "Your turn". Each takes 5-10 minutes.
Open a terminal in this folder first: `cd ~/interview-assistant`

---

## Part 1: The journey of one question

You type "What is LoRA?" and press Enter. Then:

1. **React** sends it to the backend: `POST /api/answer {"question": "What is LoRA?"}`
2. **classify.py** sees "lora" → type = `genai`
3. **rag.py** turns the question into 384 numbers and asks FAISS: "which note sections are closest?"
   → gets the HDFC fine-tuning section, plus your profile
4. **prompts.py** glues together: the rules + those notes + the GenAI style
5. **llm.py** sends that to Groq with `stream=True`; words come back a few at a time
6. **main.py** passes each piece straight to the browser; **App.jsx** adds it to the screen

**Say it in one line:** "The question is classified, relevant notes are retrieved from a FAISS index,
and a Groq LLM streams a short answer grounded in those notes."

---

## Part 2: Chunks and embeddings (`backend/rag.py`)

- **Chunk:** one `## section` of a notes file. Small chunks = precise search.
- **Embedding:** a list of numbers that captures meaning. "fine-tuning a model" and "training adapters"
  get similar numbers even with different words.
- **Normalise + inner product = cosine similarity:** how much two vectors point the same way (1 = same meaning).
- **Why the query prefix?** The bge model was trained with "Represent this sentence for searching relevant passages: "
  in front of questions, so we do the same.
- **Why always add the profile?** A small model did not link "Tell me about yourself" to the Profile section,
  so we pin it into every prompt. Simple fix, easy to explain.

**Your turn:** run this and look at the scores.

```bash
cd backend && ../.venv/bin/python -c "from rag import Retriever; r=Retriever(); [print(c['score'], c['source']) for c in r.search('How did you deploy your models?')]"; cd ..
```

Which project came first? Why does that make sense?

---

## Part 3: The classifier (`backend/classify.py`)

Each type has a keyword list. We count hits; the most hits wins.
`\b` in the regex means "a word starts here", so `dp` does not match inside "adapt".

**Your turn:** "Explain normal forms" currently gives `general`. Add `"normal form"` to the `sql` list, then check:

```bash
cd backend && ../.venv/bin/python -c "from classify import classify; print(classify('Explain normal forms'))"; cd ..
```

---

## Part 4: The prompt (`backend/prompts.py`)

The **base** rules: first person, under 120 words, one-line answer + bullets + one example,
and **never invent numbers that are not in the notes** (this is what stops made-up projects).
The **style** changes by type: DSA gets Big-O + a tiny snippet, SQL gets a query, HR gets a STAR story.

**Your turn:** in `STYLE["hr"]`, add: "End with one sentence linking the story to the job." Restart and ask
"Tell me about a time you failed".

---

## Part 5: Streaming (`backend/llm.py`, `main.py`, `App.jsx`)

- Backend: `stream_answer` is a **generator** (it uses `yield`). FastAPI's `StreamingResponse` sends each
  yielded piece immediately.
- Frontend: `res.body.getReader()` reads the response piece by piece; each piece is added with
  `setAnswer(prev => prev + piece)`.
- Why: the user sees the first words in well under a second instead of waiting for the full answer.
  The page shows "first words in ___ ms" so you can measure it.

**Your turn:** in `llm.py` find `max_tokens=900 if kind in ("dsa", "sql") else 450`. Why do coding answers
get more room than HR answers? (Hint: code blocks are long.)

---

## Part 6: The React page (`frontend/src/App.jsx`)

`useState` holds what the screen shows (question, answer, type, sources, loading).
When state changes, React redraws. Example chips call `ask(example)` directly.

**Your turn:** add a "Clear" button next to "Answer" that empties the question and the answer.
Hint: `<button type="button" onClick={() => { setQuestion(""); setAnswer(""); }}>Clear</button>`.
Run `cd frontend && npm run dev` to see changes live.

---

## Part 7: Voice (`frontend/src/voice.js`)

- **Browser mode:** Chrome, Edge and Safari have speech recognition built in. `interimResults = true` shows words
  while you speak. Every new word restarts a 1.8-second timer; when it runs out, the question is "finished"
  and sent. That is simple **question-end detection**.
- **Record mode:** Firefox has no built-in recognition, so we record audio (`MediaRecorder`) and send it to
  `/api/transcribe`, which uses Groq's free **Whisper** model.
- `lang = "en-IN"` tunes it for an Indian English accent.

**Your turn:** change `SILENCE_MS` from 1800 to 2500. Is it better for long questions? Which value feels right?

---

## Part 8: Upload your own files (`backend/rag.py`, `main.py`)

- `.md` notes are cut at `## ` headings. PDFs have no fixed headings, so they are cut into **900-character pieces
  with 150 characters of overlap**. The overlap keeps a sentence that falls on the border whole in at least one piece.
- After every upload or delete, the index is rebuilt (only takes a second for small data).
- `safe_name()` keeps only the file name, so a sneaky name like `../../.env` cannot write outside `data/uploads`.

**Your turn:** upload a job description as a `.txt` file in "My files", then ask "Why do you want this role?".
Open "Notes used". Did it use your file?

---

## Part 9: Phone access and the PIN (`run.sh --phone`, `main.py`)

- Phones allow the microphone only on **https** pages. `cloudflared` creates a free temporary https address that
  forwards to your Mac. `phone_link.py` prints it as a QR code.
- That address is on the internet, so the app needs a lock: every `/api` call must send the PIN in an
  `X-App-Pin` header. `secrets.compare_digest` compares in constant time, so nobody can guess the PIN by timing.
- `run.sh --phone` refuses to start without a PIN of at least 4 digits.

**Your turn:** explain in one sentence why we do not just open `http://<Mac IP>:8000` on the phone.
(Answer: plain http blocks the microphone on phones.)

---

## Viva-style questions (practise saying these out loud)

1. **Why RAG and not fine-tuning here?** My notes change often; RAG only needs a re-index, no retraining.
2. **Why FAISS flat index?** ~30 chunks, so exact search is instant; approximate search matters at millions.
3. **Why Groq and not a local model?** 8 GB RAM: an 8B model would swap and be slow; Groq's free tier is fast.
   Embeddings stay local because they are small.
4. **How do you stop it inventing things?** The prompt says examples must come from the retrieved notes,
   temperature is low (0.3), and the UI shows which notes were used, so I can check.
5. **How does it know the question has ended?** Silence detection: 1.8 s with no new words.
6. **Which model and why?** gpt-oss-120b on Groq: in my test the 20B model invented numbers, the 120B one did not, and it still starts answering in under a second.
7. **How is it secured on the phone?** https tunnel + PIN on every API call, checked in constant time.
8. **What would you improve?** A hand-graded evaluation set of 30 questions (like my HDFC two-grader review),
   a latency report, and an LLM-based classifier.
