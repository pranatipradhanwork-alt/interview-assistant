"""Projects, like Claude Projects: each one has its own files and instructions.

Plain words:
- A project = a name, instructions ("keep answers under 60 words", "this is a
  RAG-heavy role") and files (job description, company notes, another resume).
- The BROWSER keeps the real copy of every project (in localStorage). The server
  only keeps a working copy in memory: the file text cut into chunks plus their
  embedding vectors. Why: the free Render server forgets everything on restart.
  When that happens the server answers 409 "send me the project again", the app
  re-sends it, and nothing is lost.
- Each version of a project has a "rev" (a short hash the browser makes from its
  contents), so the server knows when its copy is out of date.
"""
import re
import threading
from collections import OrderedDict

import numpy as np

from rag import content_words, embed, split_by_headings_text, split_by_size_text

MAX_PROJECTS = 30          # kept in memory; the least recently used is dropped first
MAX_FILES = 10
MAX_FILE_CHARS = 200_000   # about 60 pages of text
MAX_INSTRUCTIONS = 2_000
ID_RE = re.compile(r"^[a-z0-9]{6,32}$")

_lock = threading.Lock()
_projects: "OrderedDict[str, dict]" = OrderedDict()


def valid_id(pid: str) -> bool:
    return bool(ID_RE.match(pid or ""))


def put(pid: str, rev: str, name: str, instructions: str, files: list[dict]) -> int:
    """Store (or replace) a project and embed its files. Returns the chunk count."""
    chunks = []
    for f in files[:MAX_FILES]:
        text = f["text"][:MAX_FILE_CHARS]
        fname = f["name"]
        if "\n## " in text:
            chunks += split_by_headings_text(fname, text)
        else:
            chunks += split_by_size_text(fname, text)
    for c in chunks:
        c["source"] = f"{name} > {c['source']}"
    vectors = embed([c["text"] for c in chunks]) if chunks else np.zeros((0, 384), dtype="float32")
    with _lock:
        _projects[pid] = {"rev": rev, "name": name, "instructions": instructions[:MAX_INSTRUCTIONS],
                          "chunks": chunks, "vectors": vectors}
        _projects.move_to_end(pid)
        while len(_projects) > MAX_PROJECTS:
            _projects.popitem(last=False)
    return len(chunks)


def get(pid: str, rev: str) -> dict | None:
    """The project if the server has this exact version, else None (-> 409)."""
    with _lock:
        p = _projects.get(pid)
        if p is None or p["rev"] != rev:
            return None
        _projects.move_to_end(pid)
        return p


def delete(pid: str) -> None:
    with _lock:
        _projects.pop(pid, None)


def search(project: dict, query_vec: np.ndarray, question: str, k: int = 2) -> list[dict]:
    """Best k chunks of this project's files (same scoring as the base notes)."""
    if not project["chunks"]:
        return []
    from rag import HEADING_BONUS
    sims = project["vectors"] @ query_vec[0]
    words = content_words(question)
    scored = sorted(
        ((float(s) + HEADING_BONUS * len(words & content_words(c["source"])), i, float(s))
         for i, (s, c) in enumerate(zip(sims, project["chunks"]))),
        reverse=True,
    )[:k]
    return [{**project["chunks"][i], "score": round(s, 3), "project": True} for _, i, s in scored]
