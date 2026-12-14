"""The web server. Flow for one question:

  (voice -> text) -> classify (dsa/sql/genai/hr) -> retrieve top 3 notes (FAISS)
  -> build prompt (+ last few Q&As) -> Groq streams the answer -> browser shows it live

Other jobs: upload your own files into the search index, and a PIN lock so
only you can use the app when it is opened from your phone over the internet.
"""
import json
import os
import re
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from classify import classify
from llm import stream_answer, transcribe
from prompts import build_system_prompt
from rag import ALLOWED, ROOT, UPLOAD_DIR, Retriever, build_index
import voice_eval

load_dotenv(ROOT / ".env")  # reads GROQ_API_KEY and APP_PIN from the .env file

app = FastAPI(title="Interview Assistant")
retriever = Retriever()
MAX_UPLOAD_MB = 5


# ---------- PIN lock ----------
def check_pin(x_app_pin: str = Header(default="")):
    """If APP_PIN is set in .env, every /api call must send the same PIN.
    compare_digest compares in constant time, so the PIN cannot be guessed
    by measuring how fast the server says no."""
    pin = os.getenv("APP_PIN", "").strip()
    if pin and not secrets.compare_digest(x_app_pin.strip(), pin):
        raise HTTPException(401, "Wrong or missing PIN")


@app.get("/api/health")
def health():
    return {"status": "ok", "chunks": len(retriever.chunks),
            "pin_required": bool(os.getenv("APP_PIN", "").strip())}


@app.get("/api/check", dependencies=[Depends(check_pin)])
def check():
    return {"ok": True}


# ---------- Answer ----------
class Turn(BaseModel):
    q: str = Field(max_length=2000)
    a: str = Field(max_length=6000)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    history: list[Turn] = Field(default_factory=list, max_length=5)


@app.post("/api/answer", dependencies=[Depends(check_pin)])
def answer(q: Question):
    text = q.question.strip()
    if not text:
        raise HTTPException(400, "Empty question")

    kind = classify(text)
    chunks = retriever.search(text, k=3)
    system_prompt = build_system_prompt(kind, chunks)

    # Small facts go in headers so the browser can show them before the text arrives.
    headers = {
        "X-Question-Type": kind,
        "X-Sources": json.dumps([c["source"] for c in chunks], ensure_ascii=True),
    }
    history = [t.model_dump() for t in q.history]
    return StreamingResponse(
        stream_answer(system_prompt, text, kind, history),
        media_type="text/plain; charset=utf-8",
        headers=headers,
    )


# ---------- Voice ----------
@app.post("/api/transcribe", dependencies=[Depends(check_pin)])
async def transcribe_audio(audio: UploadFile = File(...)):
    data = await audio.read()
    if len(data) > 20 * 1024 * 1024:
        raise HTTPException(413, "Recording too long")
    try:
        return {"text": transcribe(audio.filename or "audio.webm", data)}
    except Exception as err:
        raise HTTPException(502, f"Could not transcribe: {err}")


# ---------- Your files ----------
def safe_name(name: str) -> str:
    """Keep only the file name and safe characters, so nobody can write
    outside data/uploads (e.g. a name like ../../.env)."""
    name = Path(name or "").name
    name = re.sub(r"[^A-Za-z0-9._ -]", "_", name).strip(" .")
    if not name or Path(name).suffix.lower() not in ALLOWED:
        raise HTTPException(400, "Only .pdf, .md and .txt files are allowed")
    return name


def reindex():
    global retriever
    build_index()
    retriever = Retriever()


@app.get("/api/files", dependencies=[Depends(check_pin)])
def list_files():
    return [
        {"name": p.name, "kb": round(p.stat().st_size / 1024, 1)}
        for p in sorted(UPLOAD_DIR.glob("*")) if p.suffix.lower() in ALLOWED
    ]


@app.post("/api/files", dependencies=[Depends(check_pin)])
async def upload_file(file: UploadFile = File(...)):
    name = safe_name(file.filename)
    data = await file.read()
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File is bigger than {MAX_UPLOAD_MB} MB")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOAD_DIR / name).write_bytes(data)
    reindex()
    return {"saved": name, "chunks": len(retriever.chunks)}


@app.delete("/api/files/{name}", dependencies=[Depends(check_pin)])
def delete_file(name: str):
    path = UPLOAD_DIR / safe_name(name)
    if not path.exists():
        raise HTTPException(404, "No such file")
    path.unlink()
    reindex()
    return {"deleted": path.name, "chunks": len(retriever.chunks)}


# ---------- Voice test (compare browser speech vs Whisper) ----------
class EngineResult(BaseModel):
    text: str = Field(default="", max_length=3000)
    ms: int | None = None


class VoiceResult(BaseModel):
    id: int
    condition: str = Field(default="quiet", max_length=30)
    browser: EngineResult | None = None
    whisper: EngineResult | None = None


@app.get("/api/voice-eval/sentences", dependencies=[Depends(check_pin)])
def voice_sentences():
    return voice_eval.SENTENCES


@app.post("/api/voice-eval/result", dependencies=[Depends(check_pin)])
def voice_result(r: VoiceResult):
    if r.id not in voice_eval.BY_ID:
        raise HTTPException(404, "Unknown sentence")
    row = {"id": r.id, "group": voice_eval.BY_ID[r.id]["group"], "condition": r.condition}
    for engine in ("browser", "whisper"):
        result = getattr(r, engine)
        if result is not None:
            row[engine] = {"text": result.text, "ms": result.ms, **voice_eval.score(r.id, result.text)}
    voice_eval.save(row)
    return row


@app.get("/api/voice-eval/summary", dependencies=[Depends(check_pin)])
def voice_summary(condition: str = "quiet"):
    rows = voice_eval.load(condition)
    return {"summary": voice_eval.summarise(rows), "done": sorted(r["id"] for r in rows)}


# Serve the built React app (frontend/dist) at "/" so one server does everything.
DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
