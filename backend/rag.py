"""RAG part 1: turn the notes in data/ into searchable vectors.

Plain words:
- Chunk: we cut each .md file at every "## " heading (one section = one chunk);
  uploaded PDFs/text files are cut into ~900-character pieces instead.
- Embed: a small local model (bge-small, ~130 MB, runs on CPU) turns each
  chunk into 384 numbers. Chunks with similar meaning get similar numbers.
- FAISS: a fast library that, given the question's numbers, finds the chunks
  whose numbers are closest. That is "retrieval".
"""
from pathlib import Path
import json

import faiss
import numpy as np
from fastembed import TextEmbedding

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
INDEX_DIR = ROOT / "backend" / "index"
MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_model = None  # loaded once, on first use


def get_model() -> TextEmbedding:
    global _model
    if _model is None:
        _model = TextEmbedding(MODEL_NAME)
    return _model


def embed(texts: list[str], is_query: bool = False) -> np.ndarray:
    if is_query:
        # bge models search better when a question gets this instruction prefix
        # (from the model card). Notes are embedded without it.
        texts = [QUERY_PREFIX + t for t in texts]
    vectors = np.array(list(get_model().embed(texts)), dtype="float32")
    faiss.normalize_L2(vectors)  # after this, inner product = cosine similarity
    return vectors


UPLOAD_DIR = DATA_DIR / "uploads"
ALLOWED = {".md", ".txt", ".pdf"}


def read_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader  # only loaded when a PDF is uploaded
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    return path.read_text(encoding="utf-8", errors="ignore")


def split_by_headings(path: Path, text: str) -> list[dict]:
    """My own notes: one chunk per '## ' section."""
    chunks = []
    doc_title = text.splitlines()[0].lstrip("# ").strip()  # the "# ..." line
    for section in text.split("\n## ")[1:]:  # [0] is just the doc title
        heading, _, body = section.partition("\n")
        if not body.strip():
            continue
        chunks.append({
            "source": f"{path.stem} > {heading.strip()}",
            # The doc title is added so "Summary" chunks know which project they are.
            "text": f"{doc_title} - {heading.strip()}\n{body.strip()}",
        })
    return chunks


def split_by_size(path: Path, text: str, size: int = 900, overlap: int = 150) -> list[dict]:
    """Uploaded files (PDF resume, notes) have no fixed headings, so we cut them
    into ~900-character pieces. The 150-character overlap means a sentence cut
    at the border still appears whole in one of the two pieces."""
    text = " ".join(text.split())  # squash extra spaces and newlines
    chunks, start, n = [], 0, 1
    while start < len(text):
        piece = text[start:start + size]
        if len(piece.strip()) > 40:
            chunks.append({"source": f"{path.name} > part {n}", "text": f"{path.name}\n{piece}"})
            n += 1
        start += size - overlap
    return chunks


def load_chunks() -> list[dict]:
    """My notes in data/*.md plus anything uploaded into data/uploads/."""
    chunks = []
    for path in sorted(DATA_DIR.glob("*.md")):
        chunks += split_by_headings(path, path.read_text(encoding="utf-8"))
    for path in sorted(UPLOAD_DIR.glob("*")):
        if path.suffix.lower() in ALLOWED:
            text = read_file(path)
            if "\n## " in text:
                chunks += split_by_headings(path, text)
            else:
                chunks += split_by_size(path, text)
    return chunks


def build_index() -> int:
    chunks = load_chunks()
    if not chunks:
        raise SystemExit(f"No notes found in {DATA_DIR}. Add some .md files first.")
    vectors = embed([c["text"] for c in chunks])
    index = faiss.IndexFlatIP(vectors.shape[1])  # exact search; fine for small data
    index.add(vectors)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_DIR / "notes.faiss"))
    (INDEX_DIR / "chunks.json").write_text(json.dumps(chunks, indent=1), encoding="utf-8")
    return len(chunks)


class Retriever:
    def __init__(self):
        self.index = faiss.read_index(str(INDEX_DIR / "notes.faiss"))
        self.chunks = json.loads((INDEX_DIR / "chunks.json").read_text(encoding="utf-8"))
        # "Always-on" context: her short profile goes into every prompt, because a
        # small embedding model does not always link "tell me about yourself" to it.
        self.profile = next((c for c in self.chunks if c["source"].startswith("resume > Profile")), None)

    def search(self, question: str, k: int = 3) -> list[dict]:
        scores, ids = self.index.search(embed([question], is_query=True), k)
        found = [
            {**self.chunks[i], "score": round(float(s), 3)}
            for s, i in zip(scores[0], ids[0])
            if i != -1
        ]
        if self.profile and all(c["source"] != self.profile["source"] for c in found):
            found.insert(0, {**self.profile, "score": None})
        return found
