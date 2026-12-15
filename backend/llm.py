"""Talk to the free Groq API: stream answers, and turn speech into text.

Plain words: "streaming" means Groq sends the answer a few words at a time
instead of waiting for the whole thing. We pass each piece straight on to the
browser, so the first words appear in well under a second.

Model: Qwen3.8 27B on Groq, with "thinking" switched off. In a 30-question test
(eval/results/v4-qwen) it started answering in 0.38 s (median) versus 0.73 s
for gpt-oss-120b, got more key facts right (28/30 vs 25/30) and invented no
numbers. gpt-oss models always think first, so they are slower to the first word.
Both model names live in .env (SMART for interview questions, FAST for small
talk), so you can switch when Groq changes its model list.
"""
import os
from typing import Iterator

from groq import APIError, AuthenticationError, Groq, RateLimitError

NEEDS_SMART = {"dsa", "sql", "genai", "hr"}
VOCAB_HINT = ("Interview about LoRA, QLoRA, RAG, FAISS, LLM, embeddings, fine-tuning, "
              "PyTorch, Hugging Face, Llama, HDFC, ROUGE-L, MLflow, FastAPI, SQL, "
              "GROUP BY, JOIN, DSA, Big-O, hash map, linked list, Kubernetes, Airflow.")
NO_KEY = ("No GROQ_API_KEY found. Open the .env file in the project folder, "
          "paste your free key from console.groq.com/keys, and restart.")


_client: Groq | None = None
_client_key = ""


def get_client() -> Groq | None:
    """One Groq client for the whole app, reused for every question.
    Speed: a new client opens a new secure (TLS) connection each time, which
    costs ~0.2-0.5 s; a reused client keeps the connection open."""
    global _client, _client_key
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return None
    if _client is None or api_key != _client_key:
        _client, _client_key = Groq(api_key=api_key, max_retries=1), api_key
    return _client


def warm_up() -> None:
    """Open the connection to Groq at start-up (listing models costs no tokens)."""
    try:
        client = get_client()
        if client:
            client.models.list()
    except Exception:
        pass  # a wrong key or no internet shows up later, on the first question


def pick_model(kind: str) -> str:
    if kind in NEEDS_SMART:
        return os.getenv("GROQ_MODEL_SMART", "qwen/qwen3.8-27b")
    return os.getenv("GROQ_MODEL_FAST", "qwen/qwen3.8-27b")


def reasoning_for(model: str) -> str:
    """How long the model "thinks" before its first visible word.
    Qwen3 can skip thinking completely ("none"): first words in ~0.3 s.
    gpt-oss cannot; "low" is its shortest (~0.6-0.8 s)."""
    return "none" if "qwen" in model.lower() else "low"


def stream_answer(system_prompt: str, question: str, kind: str,
                  history: list[dict] | None = None) -> Iterator[str]:
    client = get_client()
    if client is None:
        yield NO_KEY
        return

    # history = the last few questions and answers, so follow-ups like
    # "can you make it faster?" know what "it" means.
    messages = [{"role": "system", "content": system_prompt}]
    for turn in (history or [])[-3:]:
        messages.append({"role": "user", "content": turn["q"][:1000]})
        messages.append({"role": "assistant", "content": turn["a"][:2000]})
    messages.append({"role": "user", "content": question})

    model = pick_model(kind)
    try:
        stream = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.2,   # low = steadier, fewer made-up details
            # gpt-oss "thinks" before answering; thinking tokens count here too.
            max_tokens=1600 if kind in ("dsa", "sql") else 1000,
            reasoning_effort=reasoning_for(model),
            stream=True,
        )
        for part in stream:
            # Only the final answer is sent on; the model's hidden thinking is skipped.
            piece = part.choices[0].delta.content if part.choices else None
            if piece:
                yield piece
    except AuthenticationError:
        yield "Groq rejected the API key. Check GROQ_API_KEY in .env, then restart."
    except RateLimitError:
        yield "Free-tier limit reached for now. Wait a minute and ask again."
    except APIError as err:  # any other Groq problem: show it instead of crashing
        yield f"Groq error: {err.__class__.__name__}. Try again in a moment."


def transcribe(filename: str, audio: bytes) -> str:
    """Speech to text with Groq's free Whisper. Used when the browser has no
    built-in speech recognition (for example Firefox)."""
    client = get_client()
    if client is None:
        raise RuntimeError(NO_KEY)
    result = client.audio.transcriptions.create(
        file=(filename, audio),
        model=os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo"),
        language="en",
        # A hint of words to expect: Whisper then spells tech terms correctly
        # ("QLoRA and FAISS" instead of "Chlorine Face").
        prompt=VOCAB_HINT,
    )
    return result.text.strip()
