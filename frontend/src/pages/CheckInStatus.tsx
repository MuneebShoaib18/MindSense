import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, ApiError, type JobStatus } from "../api";
import Eyebrow from "../components/Eyebrow";
import SupportNotice from "../components/SupportNotice";

// "Analyzing your check-in" (frontend_result_states §2). Polls the status every 2.5 s (D-30).
export default function CheckInStatus() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [st, setSt] = useState<JobStatus | null>(null);
  const [reconnecting, setReconnecting] = useState(false);
  const [slow, setSlow] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const started = useRef(Date.now());

  useEffect(() => {
    let timer = 0;
    let delay = 2500;
    let stop = false;
    const poll = async () => {
      try {
        const s = await api<JobStatus>("GET", `/checkins/${id}/status`);
        setReconnecting(false);
        delay = 2500;
        setSt(s);
        if (s.status === "COMPLETED" && s.resultId) {
          navigate(`/results/${s.resultId}`, { replace: true });
          return;
        }
        if (s.status === "FAILED" || s.status === "CANCELLED") return;
      } catch (e) {
        if (e instanceof ApiError && e.status === 404) {
          setMsg("We couldn't find this check-in.");
          return;
        }
        setReconnecting(true);
        delay = Math.min(delay * 2, 20000);
      }
      setSlow(Date.now() - started.current > 120000);
      if (!stop) timer = window.setTimeout(poll, delay);
    };
    poll();
    return () => {
      stop = true;
      clearTimeout(timer);
    };
  }, [id, navigate]);

  const retry = async () => {
    setMsg(null);
    try {
      await api("POST", `/checkins/${id}/retry`);
      window.location.reload();
    } catch (e) {
      setMsg(e instanceof ApiError ? e.message : "Something went wrong.");
    }
  };

  const failed = st?.status === "FAILED";

  return (
    <main className="main narrow-main">
      <Eyebrow>Your check-in</Eyebrow>
      {failed ? (
        <>
          <h1>We couldn't finish analyzing this check-in.</h1>
          <p className="sub">No partial results were saved.</p>
          {msg && <div className="alert e">{msg}</div>}
          <div className="row" style={{ justifyContent: "flex-start", gap: 10 }}>
            <button className="btn p" onClick={retry}>
              Try again
            </button>
            <Link className="btn" to="/dashboard">
              Go to dashboard
            </Link>
          </div>
        </>
      ) : (
        <>
          <h1>
            Analyzing your <em>check-in</em>
          </h1>
          <div className="card analyzing">
            <span className="spinner" aria-hidden />
            <div>
              <b>{st?.status === "PROCESSING" ? "Analyzing your answers. This usually takes under a minute." : "Your check-in is in the queue..."}</b>
              {reconnecting && <div className="muted">Reconnecting...</div>}
              {slow && <div className="muted">This is taking longer than usual. Your report will appear in History when it's ready.</div>}
              {msg && <div className="err">{msg}</div>}
            </div>
          </div>
        </>
      )}
      <div style={{ marginTop: 24 }}>
        <SupportNotice />
      </div>
    </main>
  );
}
