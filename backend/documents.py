"""Documents, like Claude artifacts: longer write-ups made from my notes and a project's files.

Plain words: a document is a bigger answer, for example a one-page cheat sheet
for a job, a cover letter or a list of likely questions. The app streams it like
an answer and then keeps it in the "Saved" tab, where I can edit, copy or
download it. The same rules as for answers apply: only facts from my notes,
no invented numbers, "we" for team projects.
"""

TEMPLATES = {
    "cheatsheet": {
        "title": "Cheat sheet",
        "search": "projects results strengths skills experience why hire",
        "ask": (
            "Make a one-page interview cheat sheet for this role, in Markdown with these sections:\n"
            "## The role in one line\n"
            "## How my experience matches (one bullet per key requirement: requirement -> my proof)\n"
            "## 3 stories to tell (STAR in 2 lines each, with the real numbers)\n"
            "## Likely questions (5, each with a one-line answer)\n"
            "## Questions to ask them (3)\n"
            "If there is no job description, make it for a GenAI / AI-ML engineer role."
        ),
    },
    "cover": {
        "title": "Cover letter",
        "search": "about yourself strengths why hire projects results career goal",
        "ask": (
            "Write a cover letter for this role, 200 to 250 words, warm and confident, in plain "
            "English. Start with 'Dear Hiring Manager,'. Connect 2 or 3 of my real results to what "
            "the job asks for. End with my name, Pranati Pradhan. No placeholders like [Company] "
            "unless the company name is unknown; then write 'your team'."
        ),
    },
    "questions": {
        "title": "Likely questions",
        "search": "projects results strengths weakness teamwork failure skills",
        "ask": (
            "List the 10 questions this interviewer is most likely to ask, in Markdown. Mix: 4 about "
            "my projects, 3 technical for this role, 3 HR. For each: the question as a '### ' heading, "
            "then a short model answer (2 to 4 sentences) in my words, using only my notes."
        ),
    },
    "custom": {
        "title": "Document",
        "search": "",
        "ask": "",
    },
}

RULES = """You write documents for Pranati, an AI/ML engineer job seeker, from her own notes.
Use Markdown: '## ' headings, '- ' bullets, **bold** for key words.
Facts: use ONLY facts from the notes below. Every number must appear in the notes, copied
exactly. Never invent companies, projects, tools, years or results. If the job description
asks for something she has not done, say how she would learn it; never pretend she has done it.
Team projects: the HDFC assistant was a two-person team project. Say "we built" / "our HDFC
project". HER parts ("I"): she led the fine-tuning pipeline (LoRA, Llama 3.2 1B) and wrote the
training code for the fix. HER TEAMMATE's parts: the search/retrieval (RAG), the guardrails and
safety filters, and the server, and the teammate ran the final training. For those, and for the
human review, the red-team tests and every HDFC result (62% to 82%, 0.51 to 0.91, 36/36), write
"we", never "I". Her other projects (Interview Assistant, Strip Reader, Tata Steel, Voyage) are
her own: "I" is right there.

Her notes:
{context}
"""


def build(kind: str, request: str, chunks: list[dict], project: dict | None) -> tuple[str, str]:
    """Returns (system prompt, user message) for one document."""
    template = TEMPLATES[kind]
    context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in chunks) or "(no notes)"
    system = RULES.format(context=context)
    if project:
        system += f"\nThis document is for the interview project \"{project['name']}\"."
        if project["instructions"]:
            system += f"\nHer instructions for this project (follow them):\n{project['instructions']}"
    ask = template["ask"]
    if request:
        ask = f"{ask}\n\nAlso: {request}" if ask else request
    # Repeated here, right before the model writes, because a long document drifts
    # back to "I built..." otherwise.
    ask += ("\n\nReminder: HDFC was a team of two. Write \"we built\", \"our HDFC assistant\", "
            "\"we added guardrails\"; \"I\" only for leading the fine-tuning pipeline and writing "
            "the training code for the fix.")
    return system, ask


def project_context(project: dict, max_chars: int = 9000) -> list[dict]:
    """A document needs the whole job description, not only the 2 best chunks,
    so take the project's chunks in order until about 9,000 characters."""
    out, used = [], 0
    for c in project["chunks"]:
        if used + len(c["text"]) > max_chars:
            break
        out.append(c)
        used += len(c["text"])
    return out
