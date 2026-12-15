// The "Saved" tab, like Claude artifacts: answers I starred and documents the app
// wrote for me (cheat sheet, cover letter, likely questions). Everything is kept on
// this device (localStorage) and can be opened, edited, copied or downloaded.
import { useRef, useState } from "react";
import Rich from "./Rich.jsx";
import { revOf, sendProject } from "./Projects.jsx";

const KEY = "saved";

export function loadSaved() {
  try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; }
}

export function storeSaved(list) {
  try { localStorage.setItem(KEY, JSON.stringify(list)); return true; } catch { return false; }
}

export const newItemId = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;

const DOC_TYPES = [
  { kind: "cheatsheet", label: "Cheat sheet", hint: "One page for this job: how I match, 3 stories, likely questions" },
  { kind: "questions", label: "Likely questions", hint: "10 questions they will probably ask, with my answers" },
  { kind: "cover", label: "Cover letter", hint: "200-250 words for this role" },
  { kind: "custom", label: "Write your own", hint: "Tell it what to make" },
];

function download(item) {
  const name = item.title.replace(/[^A-Za-z0-9 _-]/g, "").trim().replace(/\s+/g, "_").slice(0, 60) || "document";
  const url = URL.createObjectURL(new Blob([item.content], { type: "text/markdown;charset=utf-8" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: `${name}.md` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function Viewer({ item, projectName, onBack, onChange, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState({ title: item.title, content: item.content });
  const [note, setNote] = useState("");

  async function copy() {
    try { await navigator.clipboard.writeText(item.content); setNote("Copied."); } catch { setNote("Could not copy."); }
  }

  return (
    <section className="card viewer">
      <div className="row spread">
        <button className="link" onClick={onBack}>← All saved</button>
        <span className="muted small">{item.kind === "doc" ? "Document" : "Answer"}{projectName ? ` · ${projectName}` : ""}</span>
      </div>
      {editing ? (
        <>
          <label className="field">Title
            <input value={draft.title} maxLength={120} onChange={(e) => setDraft({ ...draft, title: e.target.value })} />
          </label>
          <label className="field">Text (Markdown)
            <textarea rows={16} value={draft.content} onChange={(e) => setDraft({ ...draft, content: e.target.value })} />
          </label>
          <div className="row">
            <button className="send" onClick={() => { onChange({ ...item, ...draft, updated: Date.now() }); setEditing(false); setNote("Saved."); }}>Save</button>
            <button className="chip" onClick={() => { setDraft({ title: item.title, content: item.content }); setEditing(false); }}>Cancel</button>
          </div>
        </>
      ) : (
        <>
          <h2 className="vtitle">{item.title}</h2>
          <Rich text={item.content} />
          <div className="row actions">
            <button className="chip" onClick={() => setEditing(true)}>Edit</button>
            <button className="chip" onClick={copy}>Copy</button>
            <button className="chip" onClick={() => download(item)}>Download</button>
            <button className="link danger" onClick={() => { if (confirm(`Delete "${item.title}"?`)) onDelete(item); }}>Delete</button>
          </div>
          <p className="status" role="status">{note}</p>
        </>
      )}
    </section>
  );
}

export function SavedTab({ api, items, setItems, projectList, activeProject }) {
  const [openId, setOpenId] = useState(null);
  const [filter, setFilter] = useState("all");          // all | answer | doc
  const [onlyProject, setOnlyProject] = useState(true);
  const [making, setMaking] = useState(null);            // {kind, request} while choosing
  const [live, setLive] = useState(null);                // the document being written
  const [status, setStatus] = useState("");
  const abortRef = useRef(null);

  const nameOf = (id) => projectList.find((p) => p.id === id)?.name || "";

  function update(next) {
    if (!storeSaved(next)) setStatus("This phone's storage is full. Delete or download some saved items.");
    setItems(next);
  }

  async function create() {
    const { kind, request } = making;
    if (kind === "custom" && request.trim().length < 5) return setStatus("Say what the document should be.");
    const label = DOC_TYPES.find((t) => t.kind === kind).label;
    const title = activeProject ? `${label}: ${activeProject.name}` : label;
    const doc = { id: newItemId(), kind: "doc", title: kind === "custom" ? request.trim().slice(0, 60) : title,
                  content: "", projectId: activeProject?.id || null, created: Date.now() };
    setMaking(null); setStatus(""); setLive(doc);
    const controller = new AbortController();
    abortRef.current = controller;
    const project = activeProject ? { id: activeProject.id, rev: revOf(activeProject) } : null;
    const send = () => api("/api/document", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kind, request: request.trim(), project }), signal: controller.signal,
    });
    try {
      let res = await send();
      if (res.status === 409) { await sendProject(api, activeProject); res = await send(); }
      if (!res.ok) throw new Error(`server said ${res.status}`);
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        doc.content += decoder.decode(value, { stream: true });
        setLive({ ...doc });
      }
      if (doc.content.startsWith("Free-tier limit") || doc.content.startsWith("Groq ")) {
        setStatus(doc.content); setLive(null); return;   // do not save an error as a document
      }
      update([doc, ...items]);
      setLive(null); setOpenId(doc.id);
    } catch (err) {
      setLive(null);
      if (err.name !== "AbortError") setStatus(`Could not make it: ${err.message}.`);
    }
  }

  if (live) {
    return (
      <section className="card viewer" aria-busy="true">
        <div className="row spread">
          <span className="muted small">Writing… it is saved automatically when done</span>
          <button className="send stop" onClick={() => abortRef.current?.abort()}>Stop</button>
        </div>
        <h2 className="vtitle">{live.title}</h2>
        {live.content ? <Rich text={live.content} /> : <p className="muted">Thinking…</p>}
      </section>
    );
  }

  const open = items.find((x) => x.id === openId);
  if (open) {
    return <Viewer key={open.id} item={open} projectName={nameOf(open.projectId)} onBack={() => setOpenId(null)}
                   onChange={(it) => update(items.map((x) => (x.id === it.id ? it : x)))}
                   onDelete={(it) => { update(items.filter((x) => x.id !== it.id)); setOpenId(null); setStatus("Deleted."); }} />;
  }

  const shown = items.filter((x) =>
    (filter === "all" || x.kind === filter) &&
    (!activeProject || !onlyProject || x.projectId === activeProject.id));

  return (
    <div className="files">
      {making ? (
        <section className="card">
          <h2 className="vtitle">New document{activeProject ? ` for ${activeProject.name}` : ""}</h2>
          {!activeProject && <p className="muted small">Tip: pick a project at the top first, so it uses that job description.</p>}
          <div className="doctypes" role="radiogroup" aria-label="Document type">
            {DOC_TYPES.map((t) => (
              <button key={t.kind} role="radio" aria-checked={making.kind === t.kind}
                      className={`pcard ${making.kind === t.kind ? "on" : ""}`} onClick={() => setMaking({ ...making, kind: t.kind })}>
                <b>{t.label}</b><span className="muted">{t.hint}</span>
              </button>
            ))}
          </div>
          <label className="field">{making.kind === "custom" ? "What should it be?" : "Anything to add? (optional)"}
            <textarea rows={3} maxLength={1000} value={making.request}
                      placeholder={making.kind === "custom" ? "For example: a 2-minute self-introduction for a bank interview" : "For example: focus on evaluation"}
                      onChange={(e) => setMaking({ ...making, request: e.target.value })} />
          </label>
          <div className="row">
            <button className="send" onClick={create}>Create</button>
            <button className="chip" onClick={() => setMaking(null)}>Cancel</button>
          </div>
        </section>
      ) : (
        <button className="upload newdoc" onClick={() => { setMaking({ kind: "cheatsheet", request: "" }); setStatus(""); }}>
          + New document
        </button>
      )}

      <p className="status" role="status">{status}</p>

      <div className="row filters" role="group" aria-label="Show">
        {[["all", "All"], ["answer", "Answers"], ["doc", "Documents"]].map(([v, l]) => (
          <button key={v} className={`chip ${filter === v ? "on" : ""}`} aria-pressed={filter === v} onClick={() => setFilter(v)}>{l}</button>
        ))}
        {activeProject && (
          <label className="small muted"><input type="checkbox" checked={onlyProject} onChange={(e) => setOnlyProject(e.target.checked)} /> Only {activeProject.name}</label>
        )}
      </div>

      <ul className="filelist savedlist">
        {shown.length === 0 && (
          <li className="muted">Nothing saved yet. Tap ☆ Save under an answer, or make a document above.</li>
        )}
        {shown.map((x) => (
          <li key={x.id}>
            <button className="saveditem" onClick={() => setOpenId(x.id)}>
              <span className={`tag ${x.kind === "doc" ? "genai" : "hr"}`}>{x.kind === "doc" ? "DOC" : "ANSWER"}</span>
              <span className="stitle">{x.title}</span>
              <span className="muted small">
                {new Date(x.updated || x.created).toLocaleDateString()}{x.projectId && nameOf(x.projectId) ? ` · ${nameOf(x.projectId)}` : ""}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
