// Projects, like Claude Projects: each has its own files and instructions.
// The browser keeps the real copy (localStorage); the server gets a working copy
// with sendProject(), and asks for it again (409) if it restarted.
import { useState } from "react";

const KEY = "projects";
const MAX_FILES = 10;

export function loadProjects() {
  try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; }
}

// Returns false when the browser storage is full (big PDFs), so we can say so.
export function saveProjects(list) {
  try { localStorage.setItem(KEY, JSON.stringify(list)); return true; } catch { return false; }
}

// "420 characters" or "12k characters", never "0k".
const size = (text) => (text.length < 1000 ? `${text.length} characters` : `${Math.round(text.length / 1000)}k characters`);

function newId() {
  const abc = "abcdefghijklmnopqrstuvwxyz0123456789";
  return Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) => abc[b % abc.length]).join("");
}

// A short fingerprint of the project's contents. If anything changes, so does the rev,
// and the server knows its copy is out of date.
export function revOf(p) {
  const s = JSON.stringify([p.name, p.instructions, p.files.map((f) => [f.name, f.text])]);
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0;
  return `${h.toString(36)}-${s.length}`;
}

export async function sendProject(api, p) {
  const res = await api(`/api/projects/${p.id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rev: revOf(p), name: p.name, instructions: p.instructions, files: p.files }),
  });
  if (!res.ok) throw new Error(`could not load the project (${res.status})`);
}

export function ProjectPicker({ list, activeId, onPick }) {
  return (
    <label className="picker">
      <span className="sr-only">Project</span>
      <select value={activeId || ""} onChange={(e) => onPick(e.target.value || null)} aria-label="Project">
        <option value="">General</option>
        {list.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
      </select>
    </label>
  );
}

export function ProjectsTab({ api, list, setList, activeId, setActiveId, children }) {
  const active = list.find((p) => p.id === activeId) || null;
  const [draft, setDraft] = useState(null); // {name, instructions} while editing
  const [status, setStatus] = useState("");

  function update(next) {
    const ok = saveProjects(next);
    setList(next);
    if (!ok) setStatus("This phone's storage is full. Remove a big file or an old project.");
    return ok;
  }

  async function sync(p) {
    try { await sendProject(api, p); } catch (err) { setStatus(`Saved on this device, but ${err.message}.`); }
  }

  function create() {
    // Opens straight into the edit form; the name box is focused and ready to type.
    const p = { id: newId(), name: `Project ${list.length + 1}`, instructions: "", files: [] };
    if (update([...list, p])) { setActiveId(p.id); setDraft({ name: "", instructions: "" }); setStatus(""); }
  }

  async function saveDraft() {
    const p = { ...active, name: draft.name.trim().slice(0, 80) || active.name, instructions: draft.instructions.slice(0, 2000) };
    if (update(list.map((x) => (x.id === p.id ? p : x)))) { setDraft(null); setStatus("Saved."); sync(p); }
  }

  async function addFile(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || !active) return;
    if (active.files.length >= MAX_FILES) return setStatus(`A project can have up to ${MAX_FILES} files.`);
    setStatus(`Reading ${file.name}…`);
    const body = new FormData();
    body.append("file", file);
    const res = await api("/api/extract", { method: "POST", body });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) return setStatus(`Could not add it: ${data.detail || res.status}`);
    const p = { ...active, files: [...active.files.filter((f) => f.name !== data.name), { name: data.name, text: data.text }] };
    if (update(list.map((x) => (x.id === p.id ? p : x)))) {
      setStatus(`Added ${data.name} (${size(data.text)}).`);
      sync(p);
    }
  }

  function removeFile(name) {
    const p = { ...active, files: active.files.filter((f) => f.name !== name) };
    if (update(list.map((x) => (x.id === p.id ? p : x)))) { setStatus(`Removed ${name}.`); sync(p); }
  }

  function removeProject() {
    if (!confirm(`Delete the project "${active.name}" and its files?`)) return;
    api(`/api/projects/${active.id}`, { method: "DELETE" });
    update(list.filter((x) => x.id !== active.id));
    setActiveId(null);
    setStatus("Project deleted.");
  }

  return (
    <div className="files">
      <p className="muted">
        A project holds the files and instructions for one interview: the job description, company notes,
        a tailored resume. Answers then use them on top of your own notes.
      </p>

      <div className="projectlist" role="list">
        <button role="listitem" className={`pcard ${!activeId ? "on" : ""}`} onClick={() => setActiveId(null)}
                aria-pressed={!activeId}>
          <b>General</b><span className="muted">Only your own notes</span>
        </button>
        {list.map((p) => (
          <button role="listitem" key={p.id} className={`pcard ${p.id === activeId ? "on" : ""}`}
                  onClick={() => { setActiveId(p.id); setDraft(null); }} aria-pressed={p.id === activeId}>
            <b>{p.name}</b>
            <span className="muted">{p.files.length} file{p.files.length === 1 ? "" : "s"}{p.instructions ? " · instructions" : ""}</span>
          </button>
        ))}
        <button className="pcard new" onClick={create}>+ New project</button>
      </div>

      <p className="status" role="status">{status}</p>

      {active && (
        <section className="card project">
          {draft ? (
            <>
              <label className="field">Name
                <input value={draft.name} maxLength={80} autoFocus placeholder="For example: Acme GenAI interview"
                       onChange={(e) => setDraft({ ...draft, name: e.target.value })} />
              </label>
              <label className="field">Instructions
                <textarea rows={4} maxLength={2000} value={draft.instructions}
                          placeholder="For example: This is a RAG-heavy role at a bank. Keep answers under 60 words. Mention my HDFC project when it fits."
                          onChange={(e) => setDraft({ ...draft, instructions: e.target.value })} />
              </label>
              <div className="row">
                <button className="send" onClick={saveDraft}>Save</button>
                <button className="chip" onClick={() => setDraft(null)}>Cancel</button>
              </div>
            </>
          ) : (
            <>
              <div className="row spread">
                <h2>{active.name}</h2>
                <button className="link" onClick={() => setDraft({ name: active.name, instructions: active.instructions })}>Edit</button>
              </div>
              <p className={active.instructions ? "prose" : "muted"}>
                {active.instructions || "No instructions yet. Tap Edit to add some."}
              </p>
            </>
          )}

          <h3>Files</h3>
          <ul className="filelist">
            {active.files.length === 0 && <li className="muted">No files yet. Add the job description first.</li>}
            {active.files.map((f) => (
              <li key={f.name}>
                <span>{f.name} <span className="muted">({size(f.text)})</span></span>
                <button className="link danger" onClick={() => removeFile(f.name)} aria-label={`Remove ${f.name}`}>Remove</button>
              </li>
            ))}
          </ul>
          <div className="row spread">
            <label className="upload">
              <input type="file" accept=".pdf,.md,.txt" onChange={addFile} aria-label="Add a file to this project" />
              + Add a file
            </label>
            <button className="link danger" onClick={removeProject}>Delete project</button>
          </div>
        </section>
      )}

      {children}
    </div>
  );
}
