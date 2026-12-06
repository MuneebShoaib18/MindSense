import { useEffect, useRef, useState } from "react";
import { ApiError, uploadAudio } from "../api";

const MIN_S = 5;
const MAX_S = 120;
const fmt = (s: number) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

// Records one spoken answer (5 to 120 s) with a timer and sound level, then uploads it.
// The server encrypts it on arrival and erases it within 24 hours (D-42, D-45).
export default function VoiceRecorder(props: {
  sessionId: string;
  itemCode: string;
  savedDuration?: number;
  onSaved: (d: number | null) => void;
  onTypeInstead: () => void;
}) {
  const [phase, setPhase] = useState<"idle" | "recording" | "uploading">("idle");
  const [elapsed, setElapsed] = useState(0);
  const [level, setLevel] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [playUrl, setPlayUrl] = useState<string | null>(null);
  const rec = useRef<MediaRecorder | null>(null);
  const stopAll = useRef<() => void>(() => {});

  useEffect(() => () => stopAll.current(), []);
  useEffect(() => () => {
    if (playUrl) URL.revokeObjectURL(playUrl);
  }, [playUrl]);

  const start = async () => {
    setError(null);
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setError("We couldn't use your microphone. You can type your answer instead.");
      return;
    }
    const ctx = new AudioContext();
    const analyser = ctx.createAnalyser();
    ctx.createMediaStreamSource(stream).connect(analyser);
    const buf = new Uint8Array(analyser.fftSize);
    const chunks: Blob[] = [];
    const mime = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
    const r = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
    const t0 = performance.now();
    let raf = 0;
    const tick = () => {
      analyser.getByteTimeDomainData(buf);
      let peak = 0;
      for (const v of buf) peak = Math.max(peak, Math.abs(v - 128));
      setLevel(peak / 128);
      const s = (performance.now() - t0) / 1000;
      setElapsed(s);
      if (s >= MAX_S) r.stop();
      else raf = requestAnimationFrame(tick);
    };
    stopAll.current = () => {
      cancelAnimationFrame(raf);
      stream.getTracks().forEach((t) => t.stop());
      ctx.close().catch(() => {});
    };
    r.ondataavailable = (e) => e.data.size && chunks.push(e.data);
    r.onstop = async () => {
      stopAll.current();
      const duration = Math.min((performance.now() - t0) / 1000, MAX_S);
      setLevel(0);
      if (duration < MIN_S) {
        setPhase("idle");
        setError("That was a little short. Please speak for at least 5 seconds.");
        return;
      }
      const blob = new Blob(chunks, { type: r.mimeType || "audio/webm" });
      setPhase("uploading");
      try {
        const out = await uploadAudio(props.sessionId, props.itemCode, blob, duration);
        setPlayUrl(URL.createObjectURL(blob)); // local copy for Play only; never stored
        props.onSaved(out.durationS);
      } catch (e) {
        setError(e instanceof ApiError ? e.message : "Upload failed. Please try again.");
      }
      setPhase("idle");
    };
    rec.current = r;
    r.start(1000);
    setPhase("recording");
  };

  const saved = props.savedDuration != null;

  return (
    <div className="recorder">
      <div className="row">
        <div className="timer" aria-live="polite">
          {fmt(phase === "recording" ? elapsed : (props.savedDuration ?? 0))} <span className="muted">/ 02:00</span>
        </div>
        <div className="meter" aria-hidden>
          <i style={{ width: `${Math.round(level * 100)}%` }} />
        </div>
      </div>
      <div className="row" style={{ justifyContent: "flex-start", gap: 10, marginTop: 12, flexWrap: "wrap" }}>
        {phase === "recording" ? (
          <button className="btn d" onClick={() => rec.current?.stop()}>
            Stop recording
          </button>
        ) : (
          <button className="btn p" onClick={start} disabled={phase === "uploading"}>
            {saved ? "Re-record" : "Record"}
          </button>
        )}
        {playUrl && phase === "idle" && (
          <button className="btn" onClick={() => new Audio(playUrl).play()}>
            Play
          </button>
        )}
        <button className="btn" onClick={props.onTypeInstead} disabled={phase !== "idle"}>
          Type answer instead
        </button>
        {phase === "uploading" && <span className="muted">Saving securely...</span>}
        {saved && phase === "idle" && <span className="badge b-low">Recording saved</span>}
      </div>
      {error && <div className="err">{error}</div>}
      <div className="muted" style={{ marginTop: 8 }}>
        Speak for 5 seconds to 2 minutes. Recordings are encrypted and deleted within 24 hours.
      </div>
    </div>
  );
}
