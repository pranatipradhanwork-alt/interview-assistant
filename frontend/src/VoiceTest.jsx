// Voice test: read each sentence ONCE; both engines listen to the same speech.
// - Browser speech recognition listens live.
// - At the same time MediaRecorder records the audio, which is sent to Whisper.
// When you tap "Done", we time how long each engine takes to give its final text.
import { useEffect, useRef, useState } from "react";

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const pct = (x) => (x == null ? "–" : `${(x * 100).toFixed(1)}%`);

function Summary({ s }) {
  if (!s || (!s.browser && !s.whisper)) return null;
  const b = s.browser, w = s.whisper;
  const winner = (lowerBetter, bv, wv) =>
    bv == null || wv == null || bv === wv ? "" : (lowerBetter ? bv < wv : bv > wv) ? "browser" : "whisper";
  const rows = [
    ["Word error rate (lower is better)", pct(b?.wer), pct(w?.wer), winner(true, b?.wer, w?.wer)],
    ["Key tech words heard right", pct(b?.term_accuracy), pct(w?.term_accuracy), winner(false, b?.term_accuracy, w?.term_accuracy)],
    ["Perfect sentences", b?.perfect_sentences ?? "–", w?.perfect_sentences ?? "–", winner(false, b?.perfect_sentences, w?.perfect_sentences)],
    ["Median wait after you stop (ms)", b?.median_ms ?? "–", w?.median_ms ?? "–", winner(true, b?.median_ms, w?.median_ms)],
  ];
  const groups = Object.keys({ ...(b?.wer_by_group || {}), ...(w?.wer_by_group || {}) });
  return (
    <section className="card">
      <p className="question">Results so far ({s.sentences} sentences)</p>
      <div className="tablewrap">
        <table className="results">
          <thead><tr><th></th><th>Browser</th><th>Whisper</th></tr></thead>
          <tbody>
            {rows.map(([label, bv, wv, win]) => (
              <tr key={label}>
                <td>{label}</td>
                <td className={win === "browser" ? "win" : ""}>{bv}</td>
                <td className={win === "whisper" ? "win" : ""}>{wv}</td>
              </tr>
            ))}
            {groups.map((g) => (
              <tr key={g} className="muted">
                <td>WER: {g}</td><td>{pct(b?.wer_by_group?.[g])}</td><td>{pct(w?.wer_by_group?.[g])}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {(b?.missed_terms?.length > 0 || w?.missed_terms?.length > 0) && (
        <details>
          <summary>Missed tech words</summary>
          <p>Browser: {b?.missed_terms?.join(", ") || "none"}</p>
          <p>Whisper: {w?.missed_terms?.join(", ") || "none"}</p>
        </details>
      )}
    </section>
  );
}

function EngineLine({ name, r }) {
  if (!r) return <p className="muted">{name}: waiting…</p>;
  return (
    <div className="engine">
      <p><b>{name}</b> <span className="muted">· WER {pct(r.wer)} · terms {r.terms_hit}/{r.terms_total} · {r.ms ?? "–"} ms</span></p>
      <p className="prose">“{r.text || "(nothing heard)"}”</p>
      {r.missed_terms?.length > 0 && <p className="error small">Missed: {r.missed_terms.join(", ")}</p>}
    </div>
  );
}

export default function VoiceTest({ api }) {
  const [sentences, setSentences] = useState([]);
  const [done, setDone] = useState([]);
  const [summary, setSummary] = useState(null);
  const [index, setIndex] = useState(0);
  const [condition, setCondition] = useState("quiet");
  const [phase, setPhase] = useState("idle"); // idle | recording | scoring | scored
  const [live, setLive] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const session = useRef(null);

  async function refresh(cond = condition) {
    const res = await api(`/api/voice-eval/summary?condition=${cond}`);
    if (!res.ok) return;
    const data = await res.json();
    setSummary(data.summary);
    setDone(data.done);
    return data.done;
  }

  useEffect(() => {
    (async () => {
      const res = await api("/api/voice-eval/sentences");
      if (!res.ok) return setError("Could not load the test sentences.");
      const list = await res.json();
      setSentences(list);
      const finished = (await refresh()) || [];
      const next = list.findIndex((s) => !finished.includes(s.id));
      setIndex(next === -1 ? 0 : next);
    })();
  }, []);

  async function start() {
    setError(""); setResult(null); setLive("");
    if (!Recognition) return setError("This browser has no built-in speech recognition. Use Chrome for this test.");
    let stream;
    try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch { return setError("Microphone blocked. Allow mic access for this site."); }

    const s = { stream, parts: [], browserText: "", stopAt: null, browser: null, whisper: null };
    session.current = s;

    // Engine 1: browser recognition, live.
    const rec = new Recognition();
    rec.lang = "en-IN"; rec.continuous = true; rec.interimResults = true;
    rec.onresult = (e) => {
      s.browserText = Array.from(e.results).map((r) => r[0].transcript).join(" ").replace(/\s+/g, " ").trim();
      setLive(s.browserText);
    };
    rec.onerror = (e) => { if (e.error !== "no-speech" && e.error !== "aborted") setError(`Browser engine: ${e.error}`); };
    rec.onend = () => {
      if (s.browser) return;
      s.browser = { text: s.browserText, ms: s.stopAt ? Math.round(performance.now() - s.stopAt) : null };
      maybeFinish();
    };

    // Engine 2: the same audio recorded for Whisper.
    const recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (e) => e.data.size && s.parts.push(e.data);
    recorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      const type = recorder.mimeType || "audio/webm";
      const body = new FormData();
      body.append("audio", new Blob(s.parts, { type }), type.includes("mp4") ? "q.mp4" : "q.webm");
      const res = await api("/api/transcribe", { method: "POST", body });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) setError(`Whisper: ${data.detail || res.status}`);
      s.whisper = { text: data.text || "", ms: Math.round(performance.now() - s.stopAt) };
      maybeFinish();
    };

    s.rec = rec; s.recorder = recorder;
    recorder.start();
    rec.start();
    setPhase("recording");
  }

  function stop() {
    const s = session.current;
    if (!s) return;
    s.stopAt = performance.now();
    setPhase("scoring");
    try { s.rec.stop(); } catch { /* already stopped */ }
    if (s.recorder.state !== "inactive") s.recorder.stop();
  }

  async function maybeFinish() {
    const s = session.current;
    if (!s?.browser || !s?.whisper) return;
    const sentence = sentences[index];
    const res = await api("/api/voice-eval/result", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: sentence.id, condition, browser: s.browser, whisper: s.whisper }),
    });
    setResult(await res.json());
    setPhase("scored");
    refresh();
  }

  function next() {
    setResult(null); setLive(""); setPhase("idle");
    const after = sentences.findIndex((s, i) => i > index && !done.includes(s.id));
    const any = sentences.findIndex((s) => !done.includes(s.id));
    setIndex(after !== -1 ? after : any !== -1 ? any : (index + 1) % sentences.length);
  }

  if (!sentences.length) return <p className="muted">{error || "Loading test…"}</p>;
  const sentence = sentences[index];

  return (
    <div className="voicetest">
      <p className="muted">
        Read each sentence once at your normal speed. Both voice engines listen to the same speech,
        so the comparison is fair. Tap <b>Done</b> when you finish speaking.
      </p>
      <div className="options">
        <label>Room:&nbsp;
          <select value={condition} disabled={phase === "recording" || phase === "scoring"}
                  onChange={(e) => { setCondition(e.target.value); refresh(e.target.value); }}>
            <option value="quiet">Quiet</option>
            <option value="noisy">Noisy (fan / TV on)</option>
          </select>
        </label>
        <span>{done.length}/{sentences.length} done</span>
      </div>

      <section className="card read">
        <div className="meta">
          <span className="tag">{sentence.group.toUpperCase()}</span>
          <span className="muted">Sentence {sentence.id} of {sentences.length}</span>
          {done.includes(sentence.id) && <span className="muted">· already recorded (redo replaces it)</span>}
        </div>
        <p className="sentence">{sentence.text}</p>
        {phase === "recording" && <p className="live">● Listening… {live && <span className="muted">“{live}”</span>}</p>}
        {phase === "scoring" && <p className="muted">Scoring both engines…</p>}
        <div className="row">
          {phase === "idle" && <button className="send" onClick={start}>🎤 Start reading</button>}
          {phase === "recording" && <button className="send stop" onClick={stop}>■ Done</button>}
          {phase === "scored" && (
            <>
              <button className="send" onClick={next}>Next sentence →</button>
              <button className="chip" onClick={() => { setResult(null); setPhase("idle"); }}>Redo</button>
            </>
          )}
        </div>
        {error && <p className="error small">{error}</p>}
      </section>

      {result && (
        <section className="card">
          <EngineLine name="Browser" r={result.browser} />
          <EngineLine name="Whisper" r={result.whisper} />
        </section>
      )}

      <Summary s={summary} />
    </div>
  );
}
