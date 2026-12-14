"""Talk to the free Groq API: stream answers, and turn speech into text.

Plain words: "streaming" means Groq sends the answer a few words at a time
instead of waiting for the whole thing. We pass each piece straight on to the
browser, so the first words appear in well under a second.

Two models (both free on Groq, both OpenAI open-weight "gpt-oss"):
- SMART (120B) for every interview question: fewer mistakes, does not
  invent numbers. First words in about 1-1.5 s.
- FAST (20B) only for "general" chit-chat.
Both names live in .env, so you can switch when Groq changes its model list
(it dropped the Llama chat models in 2026).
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


def get_client() -> Groq | None:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    return Groq(api_key=api_key) if api_key else None


def pick_model(kind: str) -> str:
    if kind in NEEDS_SMART:
        return os.getenv("GROQ_MODEL_SMART", "openai/gpt-oss-120b")
    return os.getenv("GROQ_MODEL_FAST", "openai/gpt-oss-20b")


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

    try:
        stream = client.chat.completions.create(
            model=pick_model(kind),
            messages=messages,
            temperature=0.2,   # low = steadier, fewer made-up details
            # gpt-oss "thinks" before answering; thinking tokens count here too.
            max_tokens=1600 if kind in ("dsa", "sql") else 1000,
            reasoning_effort="low",  # think briefly = faster first words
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
