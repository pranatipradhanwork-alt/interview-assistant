// Voice input, two ways:
// 1. "browser": the browser's own speech recognition (Chrome, Edge, Safari on
//    iPhone/Mac, Chrome on Android). Free, shows words live while you speak.
//    When you go quiet for SILENCE_MS, we treat the question as finished.
// 2. "record": we record audio and send it to /api/transcribe, which uses
//    Groq's free Whisper model. More accurate for Indian accents and tech words,
//    but the words appear only after you stop. Used when you switch on
//    "Whisper voice", or automatically in browsers without (1) (e.g. Firefox).
//    Silence detection: we measure the mic volume; after you have spoken,
//    SILENCE_MS of quiet stops the recording.
import { useEffect, useRef, useState } from "react";

const SILENCE_MS = 1800;
const Recognition = typeof window !== "undefined" &&
  (window.SpeechRecognition || window.webkitSpeechRecognition);

const canRecord = () => !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);

function detectMode(preferWhisper) {
  if (preferWhisper && canRecord()) return "record";
  if (Recognition) return "browser";
  if (canRecord()) return "record";
  return null;
}

export function useVoice({ api, onText, onDone, preferWhisper = false }) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const mode = detectMode(preferWhisper);
  const engine = useRef(null);
  // Keep the newest callbacks in a ref so old closures never call stale code.
  const cb = useRef({ api, onText, onDone });
  useEffect(() => { cb.current = { api, onText, onDone }; });

  function startBrowser() {
    const rec = new Recognition();
    rec.lang = "en-IN";          // Indian English accent
    rec.continuous = true;       // keep listening across short pauses
    rec.interimResults = true;   // show words before they are final
    let text = "";
    let silenceTimer = null;
    let finished = false;

    const finish = () => {
      if (finished) return;
      finished = true;
      clearTimeout(silenceTimer);
      try { rec.stop(); } catch { /* already stopped */ }
      setListening(false);
      cb.current.onDone(text);
    };

    rec.onresult = (event) => {
      text = Array.from(event.results).map((r) => r[0].transcript).join(" ").replace(/\s+/g, " ").trim();
      cb.current.onText(text);
      clearTimeout(silenceTimer);
      silenceTimer = setTimeout(finish, SILENCE_MS); // quiet for 1.8 s = question over
    };
    rec.onerror = (event) => {
      if (event.error === "not-allowed") setError("Microphone blocked. Allow mic access for this site.");
      else if (event.error !== "no-speech" && event.error !== "aborted") setError(`Mic error: ${event.error}`);
    };
    rec.onend = finish;

    engine.current = { stop: finish };
    rec.start();
    setListening(true);
  }

  async function startRecorder() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const recorder = new MediaRecorder(stream);
    const parts = [];
    recorder.ondataavailable = (e) => e.data.size && parts.push(e.data);
    recorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop()); // turn the mic light off
      setListening(false);
      const type = recorder.mimeType || "audio/webm";
      const body = new FormData();
      body.append("audio", new Blob(parts, { type }), type.includes("mp4") ? "q.mp4" : "q.webm");
      cb.current.onText("(turning speech into text…)");
      const res = await cb.current.api("/api/transcribe", { method: "POST", body });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) { cb.current.onText(""); return setError(data.detail || "Could not transcribe"); }
      cb.current.onText(data.text);
      cb.current.onDone(data.text);
    };
    // Volume meter: AnalyserNode gives the loudness of the mic every frame.
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const analyser = audioCtx.createAnalyser();
    audioCtx.createMediaStreamSource(stream).connect(analyser);
    const samples = new Uint8Array(analyser.fftSize);
    let spoke = false;
    let quietSince = performance.now();
    const stopRecording = () => {
      if (recorder.state !== "inactive") recorder.stop();
      audioCtx.close().catch(() => {});
    };
    const watch = () => {
      if (recorder.state === "inactive") return;
      analyser.getByteTimeDomainData(samples);
      // RMS loudness: 0 = silent; ~0.02+ = someone talking near the mic.
      const rms = Math.sqrt(samples.reduce((sum, v) => sum + ((v - 128) / 128) ** 2, 0) / samples.length);
      const now = performance.now();
      if (rms > 0.02) { spoke = true; quietSince = now; }
      if (spoke && now - quietSince > SILENCE_MS) return stopRecording();
      requestAnimationFrame(watch);
    };

    engine.current = { stop: stopRecording };
    recorder.start();
    setListening(true);
    requestAnimationFrame(watch);
  }

  async function start() {
    setError("");
    try {
      if (mode === "browser") startBrowser();
      else if (mode === "record") await startRecorder();
    } catch (err) {
      setListening(false);
      setError(err.name === "NotAllowedError"
        ? "Microphone blocked. Allow mic access for this site."
        : `Mic error: ${err.message}`);
    }
  }

  return { mode, supported: mode !== null, listening, error, start, stop: () => engine.current?.stop() };
}
