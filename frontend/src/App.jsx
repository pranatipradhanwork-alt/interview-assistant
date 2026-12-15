import { useEffect, useRef, useState } from "react";
import { useVoice } from "./voice.js";
import VoiceTest from "./VoiceTest.jsx";
import { ProjectPicker, ProjectsTab, loadProjects, revOf, sendProject } from "./Projects.jsx";
import Rich from "./Rich.jsx";
import { SavedTab, loadSaved, newItemId, storeSaved } from "./Saved.jsx";

const EXAMPLES = [
  "Tell me about yourself",
  "What is RAG and why did you use it?",
  "Find duplicates in an array",
  "Second highest salary in SQL",
  "How do you handle imbalanced data?",
  "What is your biggest weakness?",
];

// Small helpers for browser storage. Wrapped in try/catch because private
// windows can block storage; the app must still work without it.
const store = {
  get(key, fallback) {
    try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
  },
  set(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* ignore */ }
  },
};

function AnswerCard({ item, live, saved, onSave }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try { await navigator.clipboard.writeText(item.a); setCopied(true); setTimeout(() => setCopied(false), 1200); } catch { /* ignore */ }
  }
  return (
    <section className="card" aria-busy={live ? "true" : undefined}>
      <div className="meta">
        {item.kind && <span className={`tag ${item.kind}`}>{item.kind.toUpperCase()}</span>}
        {item.ms != null && <span className="muted">first words in {item.ms} ms</span>}
        {!live && item.a && <button className="link" onClick={copy} aria-label="Copy this answer">{copied ? "Copied" : "Copy"}</button>}
        {!live && item.a && onSave && (
          <button className="link" onClick={() => onSave(item)} disabled={saved} aria-label={saved ? "Saved" : "Save this answer"}>
            {saved ? "★ Saved" : "☆ Save"}
          </button>
        )}
      </div>
      <p className="question">{item.q}</p>
      {item.a ? <Rich text={item.a} /> : <p className="muted">Thinking…</p>}
      {item.sources?.length > 0 && (
        <details>
          <summary>Notes used ({item.sources.length})</summary>
          <ul>{item.sources.map((s) => <li key={s}>{s}</li>)}</ul>
        </details>
      )}
    </section>
  );
}

function PinScreen({ onOk }) {
  const [pin, setPin] = useState("");
  const [error, setError] = useState("");
  async function submit(e) {
    e.preventDefault();
    const res = await fetch("/api/check", { headers: { "X-App-Pin": pin } });
    if (res.ok) { store.set("pin", pin); onOk(pin); return; }
    if (res.status === 401) return setError("Wrong PIN");
    const body = await res.json().catch(() => ({}));
    setError(body.detail || "Server problem, try again");
  }
  return (
    <main className="center">
      <form className="pin" onSubmit={submit}>
        <h1>Interview Assistant</h1>
        <p className="muted">Enter your PIN</p>
        <input type="password" inputMode="numeric" value={pin} autoFocus
               onChange={(e) => setPin(e.target.value)} aria-label="PIN" />
        <button type="submit">Unlock</button>
        {error && <p className="error">{error}</p>}
      </form>
    </main>
  );
}

function FilesTab({ api }) {
  const [files, setFiles] = useState([]);
  const [status, setStatus] = useState("");

  async function load() {
    const res = await api("/api/files");
    if (res.ok) setFiles(await res.json());
  }
  useEffect(() => { load(); }, []);

  async function upload(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setStatus(`Adding ${file.name}…`);
    const body = new FormData();
    body.append("file", file);
    const res = await api("/api/files", { method: "POST", body });
    const data = await res.json().catch(() => ({}));
    setStatus(res.ok ? `Added ${data.saved}. The app now knows ${data.chunks} note pieces.` : `Failed: ${data.detail}`);
    load();
  }

  async function remove(name) {
    if (!confirm(`Remove ${name}?`)) return;
    const res = await api(`/api/files/${encodeURIComponent(name)}`, { method: "DELETE" });
    setStatus(res.ok ? `Removed ${name}.` : "Could not remove it.");
    load();
  }

  return (
    <div className="files">
      <p className="muted">
        Add your resume, project notes or job description (.pdf, .md, .txt, up to 5 MB).
        Answers will use them. Your built-in notes in <code>data/</code> are always included.
      </p>
      <label className="upload">
        <input type="file" accept=".pdf,.md,.txt" onChange={upload} aria-label="Add a file" />
        + Add a file
      </label>
      <p className="status" role="status">{status}</p>
      <ul className="filelist">
        {files.length === 0 && <li className="muted">No uploaded files yet.</li>}
        {files.map((f) => (
          <li key={f.name}>
            <span>{f.name} <span className="muted">({f.kb} KB)</span></span>
            <button className="link danger" onClick={() => remove(f.name)}>Remove</button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function App() {
  const [pin, setPin] = useState(() => store.get("pin", ""));
  const [locked, setLocked] = useState(null); // null = checking
  const [tab, setTab] = useState("ask");
  const [question, setQuestion] = useState("");
  const [current, setCurrent] = useState(null);
  const [history, setHistory] = useState(() => store.get("history", []));
  const [followUp, setFollowUp] = useState(true);
  const [autoSend, setAutoSend] = useState(() => store.get("autoSend", true));
  const [whisper, setWhisper] = useState(() => store.get("whisper", false));
  const [error, setError] = useState("");
  const [projectList, setProjectList] = useState(loadProjects);
  const [savedItems, setSavedItems] = useState(loadSaved);
  const [activeId, setActiveId] = useState(() => store.get("activeProject", null));
  const abortRef = useRef(null);
  const activeProject = projectList.find((p) => p.id === activeId) || null;

  const api = (url, opts = {}) =>
    fetch(url, { ...opts, headers: { ...(opts.headers || {}), "X-App-Pin": pin } });

  // On load: does the server want a PIN, and is the saved one still right?
  useEffect(() => {
    (async () => {
      try {
        const health = await (await fetch("/api/health")).json();
        if (!health.pin_required) return setLocked(false);
        const ok = (await api("/api/check")).ok;
        setLocked(!ok);
      } catch { setLocked(false); setError("Cannot reach the server. Is it running?"); }
    })();
  }, [pin]);

  useEffect(() => store.set("history", history.slice(0, 30)), [history]);
  useEffect(() => store.set("autoSend", autoSend), [autoSend]);
  useEffect(() => store.set("whisper", whisper), [whisper]);
  useEffect(() => store.set("activeProject", activeProject ? activeId : null), [activeId, activeProject]);
  // Speed: send the chosen project to the server as soon as it is picked, so the
  // first question does not wait for its files to be embedded.
  useEffect(() => {
    if (activeProject && locked === false) sendProject(api, activeProject).catch(() => {});
  }, [activeId, locked]);

  const voice = useVoice({
    api,
    preferWhisper: whisper,
    onText: (text) => setQuestion(text),
    onDone: (text) => { if (autoSend && text.trim().length >= 3) ask(text); },
  });

  async function ask(q) {
    const text = (q ?? question).trim();
    if (text.length < 3) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setError("");
    setQuestion("");
    const item = { q: text, a: "", kind: "", sources: [], ms: null, at: Date.now() };
    setCurrent(item);
    const started = performance.now();
    // Last 3 finished Q&As go along, so follow-ups ("optimise it") make sense.
    const context = followUp ? history.slice(0, 3).reverse().map(({ q, a }) => ({ q, a })) : [];

    const project = activeProject ? { id: activeProject.id, rev: revOf(activeProject) } : null;
    const send = () => api("/api/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: text, history: context, project }),
      signal: controller.signal,
    });

    try {
      let res = await send();
      if (res.status === 409) {
        // The server restarted (free hosting) and forgot the project: send it, then ask again.
        await sendProject(api, activeProject);
        res = await send();
      }
      if (res.status === 401) { setLocked(true); return; }
      if (!res.ok) throw new Error(`server said ${res.status}`);

      item.kind = res.headers.get("X-Question-Type") || "";
      item.sources = JSON.parse(res.headers.get("X-Sources") || "[]");

      // Streaming: read the body piece by piece and show each piece at once.
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (item.ms == null) item.ms = Math.round(performance.now() - started);
        item.a += decoder.decode(value, { stream: true });
        setCurrent({ ...item });
      }
      setHistory((h) => [item, ...h]);
      setCurrent(null);
    } catch (err) {
      if (err.name === "AbortError") {
        if (item.a) setHistory((h) => [{ ...item, a: item.a + " …(stopped)" }, ...h]);
        setCurrent(null);
      } else {
        setError(`Could not get an answer: ${err.message}.`);
        setCurrent(null);
      }
    }
  }

  function stop() { abortRef.current?.abort(); }

  // ☆ Save on an answer: keep it in the Saved tab, under the project it was asked in.
  function saveAnswer(item) {
    const next = [{ id: newItemId(), kind: "answer", title: item.q, content: item.a, source: item.at,
                    projectId: activeProject?.id || null, created: Date.now() }, ...savedItems];
    if (!storeSaved(next)) return setError("This phone's storage is full. Delete or download some saved items.");
    setSavedItems(next);
  }
  const savedSources = new Set(savedItems.map((x) => x.source).filter(Boolean));

  if (locked === null) return <main className="center"><p className="muted">Loading…</p></main>;
  if (locked) return <PinScreen onOk={(p) => { setPin(p); setLocked(false); }} />;

  const busy = current !== null;

  return (
    <div className="app">
      <header className="top">
        <div className="titlebar">
          <h1>Interview Assistant</h1>
          <ProjectPicker list={projectList} activeId={activeProject ? activeId : null} onPick={setActiveId} />
        </div>
        <nav aria-label="Sections">
          <button className={tab === "ask" ? "on" : ""} aria-current={tab === "ask" ? "page" : undefined} onClick={() => setTab("ask")}>Ask</button>
          <button className={tab === "files" ? "on" : ""} aria-current={tab === "files" ? "page" : undefined} onClick={() => setTab("files")}>Projects</button>
          <button className={tab === "saved" ? "on" : ""} aria-current={tab === "saved" ? "page" : undefined} onClick={() => setTab("saved")}>Saved</button>
          <button className={tab === "test" ? "on" : ""} aria-current={tab === "test" ? "page" : undefined} onClick={() => setTab("test")}>Voice</button>
        </nav>
      </header>

      <p className="sr-only" aria-live="polite">{!busy && history[0]?.a ? `Answer ready: ${history[0].q}` : ""}</p>
      <main className="content">
        {tab === "test" ? (
          <VoiceTest api={api} />
        ) : tab === "saved" ? (
          <SavedTab api={api} items={savedItems} setItems={setSavedItems}
                    projectList={projectList} activeProject={activeProject} />
        ) : tab === "files" ? (
          <ProjectsTab api={api} list={projectList} setList={setProjectList}
                       activeId={activeProject ? activeId : null} setActiveId={setActiveId}>
            <details className="shared">
              <summary>Files for every project (saved on the server)</summary>
              <FilesTab api={api} />
            </details>
          </ProjectsTab>
        ) : (
          <>
            {error && <div className="error" role="alert">{error}</div>}
            {current && <AnswerCard item={current} live />}
            {!current && history.length === 0 && (
              <div className="welcome">
                <p className="muted">Tap the mic and speak a question, or type one. Try:</p>
                <div className="examples">
                  {EXAMPLES.map((ex) => (
                    <button key={ex} className="chip" onClick={() => ask(ex)}>{ex}</button>
                  ))}
                </div>
              </div>
            )}
            {history.map((item) => <AnswerCard key={item.at} item={item} saved={savedSources.has(item.at)} onSave={saveAnswer} />)}
            {history.length > 0 && (
              <button className="link muted clear" onClick={() => { if (confirm("Clear all past answers?")) setHistory([]); }}>
                Clear history
              </button>
            )}
          </>
        )}
      </main>

      {tab === "ask" && (
        <footer className="composer">
          <div className="options">
            <label><input type="checkbox" checked={followUp} onChange={(e) => setFollowUp(e.target.checked)} /> Follow-up</label>
            <label><input type="checkbox" checked={autoSend} onChange={(e) => setAutoSend(e.target.checked)} /> Auto-send after I stop talking</label>
            <label title="Groq Whisper: more accurate, words appear after you stop">
              <input type="checkbox" checked={whisper} disabled={voice.listening} onChange={(e) => setWhisper(e.target.checked)} /> Whisper voice
            </label>
            <span className="live" role="status">{voice.listening ? `● ${voice.mode === "browser" ? "Listening" : "Recording"}` : ""}</span>
          </div>
          <form onSubmit={(e) => { e.preventDefault(); ask(); }}>
            <button type="button" className={`mic ${voice.listening ? "on" : ""}`}
                    onClick={voice.listening ? voice.stop : voice.start}
                    disabled={!voice.supported}
                    aria-label={voice.listening ? "Stop listening" : "Speak a question"}
                    title={voice.supported ? "" : "This browser cannot record audio"}>
              {voice.listening ? "■" : "🎤"}
            </button>
            <textarea value={question} rows={2} aria-label="Interview question"
                      onChange={(e) => setQuestion(e.target.value)}
                      onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ask(); } }}
                      placeholder="Ask an interview question…" />
            {busy ? (
              <button type="button" className="send stop" onClick={stop}>Stop</button>
            ) : (
              <button type="submit" className="send" disabled={question.trim().length < 3}>Ask</button>
            )}
          </form>
          {voice.error && <p className="error small">{voice.error}</p>}
        </footer>
      )}
    </div>
  );
}
