import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, type MlEstimate, type QScore, type Result as R } from "../api";
import Eyebrow from "../components/Eyebrow";

const title = (s: string) => s.charAt(0) + s.slice(1).toLowerCase().replace(/_/g, " ");
const PHQ8_RANGES = ["Minimal 0 to 4", "Mild 5 to 9", "Moderate 10 to 14", "Moderately severe 15 to 19", "Severe 20 to 24"];
const GAD7_RANGES = ["Minimal 0 to 4", "Mild 5 to 9", "Moderate 10 to 14", "Severe 15 to 21"];
const LEVEL_BADGE: Record<string, string> = { LOW: "b-low", MODERATE: "b-mod", HIGH: "b-high", INCONCLUSIVE: "b-grey" };

// Notification transparency line (frontend_result_states §5). Never implies monitoring or a response.
function notificationLine(n: R["counselorNotification"]): string | null {
  if (n.status === "NOT_REQUIRED") return null;
  if (n.status === "SEEN" && n.accessRevokedAt) return "Your counselor saw this notification before you turned sharing off. They can no longer open your results.";
  if (n.status === "AWAITING_COUNSELOR" || n.status === "SEEN")
    return `Because you share results, an item was placed on ${n.counselorName ?? "your counselor"}'s MindSense dashboard. This is not an emergency alert. No one is monitoring it in real time, and your counselor may not see it for some time.`;
  if (n.status === "REVIEWED") return "Your counselor marked this result as reviewed in MindSense.";
  if (n.status === "WITHDRAWN") return "You turned sharing off, so this result is no longer visible to your counselor.";
  if (n.reason === "SHARING_OFF") return "No counselor was notified because sharing is off. You can change this in Privacy Settings.";
  if (n.reason === "NO_COUNSELOR_LINKED") return "No counselor was notified because you haven't linked one.";
  return "Your linked counselor isn't available right now, so they haven't been notified. Please use the helplines or contact your counseling office.";
}

function Unscored({ q }: { q: QScore }) {
  return <p className="unscored">{q.status === "SKIPPED" ? "You skipped this questionnaire." : "This questionnaire wasn't finished, so it wasn't scored."}</p>;
}

function Scale({ total, max }: { total: number; max: number }) {
  return (
    <div className="scale" aria-hidden>
      <i style={{ left: `${(total / max) * 100}%` }} />
    </div>
  );
}

function QCard(props: { name: string; q: QScore; ranges?: string[] }) {
  const { q } = props;
  return (
    <div className="card">
      <div className="label">{props.name}</div>
      {q.status !== "SCORED" ? (
        <Unscored q={q} />
      ) : (
        <>
          <div className="score">
            {q.total} <span>/ {q.max}</span> {q.category && <em>· {title(q.category)}</em>}
          </div>
          {props.ranges && (
            <>
              <Scale total={q.total!} max={q.max} />
              <div className="muted ranges">{props.ranges.join(" · ")}</div>
            </>
          )}
          {q.positiveScreen && <p className="positive">Positive screen: talking to a counselor or doctor for further evaluation is recommended. This is not a diagnosis.</p>}
        </>
      )}
    </div>
  );
}

function PtsdCard({ q }: { q: QScore }) {
  return (
    <div className="card">
      <div className="label">PC-PTSD-5</div>
      {q.status !== "SCORED" ? (
        <Unscored q={q} />
      ) : q.traumaExposure === false ? (
        <p>Score 0: no exposure to a very stressful event was reported.</p>
      ) : (
        <>
          <div className="score">
            {q.total} <span>/ 5</span>
          </div>
          {q.positiveScreen && <p className="positive">Meets the screening cut-off used for further evaluation.</p>}
        </>
      )}
      <p className="muted" style={{ marginTop: 10 }}>
        {q.limitation}
      </p>
    </div>
  );
}

function MlCard({ name, m }: { name: string; m: MlEstimate }) {
  return (
    <div className="card">
      <div className="label">{name}</div>
      {m.level === "INCONCLUSIVE" ? (
        <>
          <span className="badge b-grey">Inconclusive</span>
          <p className="unscored">
            {m.reason === "INSUFFICIENT_TEXT"
              ? "Not enough text to analyze. This is not a low result."
              : m.reason === "MODEL_UNAVAILABLE"
                ? "The AI analysis isn't available yet in this version of MindSense. This is not a low result."
                : "The analysis wasn't confident enough to give an estimate. This is not a low result."}
          </p>
        </>
      ) : (
        <>
          <span className={`badge ${LEVEL_BADGE[m.level]}`}>{title(m.level)}</span> {m.confidence && <span className="muted">{title(m.confidence)} confidence</span>}
          {m.factors.length > 0 && (
            <ol className="factors">
              {m.factors.map((f) => (
                <li key={f.rank}>
                  {f.label} <span className="badge b-blue">{f.modality === "AUDIO" ? "Voice" : "Text"}</span>
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </div>
  );
}

// Screening report (screen 6; UC-05; frontend_result_states §3). Sections A and B are never combined.
export default function Result() {
  const { id } = useParams();
  const [r, setR] = useState<R | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<R>("GET", `/results/${id}`).then(setR).catch((e) => setError(e instanceof ApiError ? e.message : "Could not load the report."));
  }, [id]);

  if (error) return <main className="main"><div className="alert e">{error}</div></main>;
  if (!r) return <main className="main"><div className="empty">Loading...</div></main>;

  const line = notificationLine(r.counselorNotification);
  const date = new Date(r.createdAt).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });

  return (
    <main className="main">
      <div className="disclaimer-bar">{r.disclaimer}</div>
      <Eyebrow>Screening report</Eyebrow>
      <h1>
        Your check-in <em>results</em>
      </h1>
      <div className="sub">
        {date} · {r.inputMode === "VOICE" ? "Voice" : "Text"} check-in
      </div>

      {/* Safety section */}
      {r.safety.crisis ? (
        <div className="crisis-banner">
          <b>You told us you've been having a very hard time. Please reach out now:</b>
          <div className="helplines">
            {r.safety.helplines.map((h) => (
              <a key={h.phone} className="helpline" href={`tel:${h.phone.replace(/-/g, "")}`}>
                <span>{h.name}</span>
                <b>{h.phone}</b>
              </a>
            ))}
          </div>
          <p>{r.notMonitored}</p>
        </div>
      ) : r.safety.status === "UNKNOWN" ? (
        <div className="notice" style={{ marginBottom: 18 }}>
          You didn't answer the safety question. Support is always available: {r.safety.helplines.map((h) => `${h.name} ${h.phone}`).join(" · ")}.
        </div>
      ) : null}
      <p className="muted" style={{ marginBottom: 14 }}>
        {r.safety.note}
      </p>
      {line && <div className="notice" style={{ marginBottom: 26 }}>{line}</div>}

      {/* Section A */}
      <h2>
        A. Validated questionnaire <em>scores</em>
      </h2>
      <p className="muted" style={{ marginBottom: 14 }}>
        Standard screening questionnaires. Scores show screening ranges, not diagnoses.
      </p>
      <div className="grid three">
        <QCard name="PHQ-8 (depression)" q={r.questionnaires.phq8} ranges={PHQ8_RANGES} />
        <QCard name="GAD-7 (anxiety)" q={r.questionnaires.gad7} ranges={GAD7_RANGES} />
        <PtsdCard q={r.questionnaires.pcptsd5} />
      </div>

      {/* Section B */}
      <h2 style={{ marginTop: 34 }}>
        B. {r.ml.label.replace(" (preliminary estimate)", "")} <em>(preliminary estimate)</em>
      </h2>
      <p className="muted" style={{ marginBottom: 14 }}>
        An experimental estimate. It may be wrong and is shown separately from the questionnaires.
      </p>
      <div className="grid cols">
        <MlCard name="Depression" m={r.ml.depression} />
        <MlCard name="PTSD" m={r.ml.ptsd} />
      </div>
      <p className="muted" style={{ marginTop: 12 }}>
        {r.ml.anxietyNote}
      </p>

      <div className="card support" style={{ marginTop: 30 }}>
        <div className="label">Support</div>
        <p>
          Helplines: {r.safety.helplines.map((h) => `${h.name} ${h.phone}`).join(" · ")}. {r.notMonitored}
        </p>
        <p className="muted attrib">{r.questionnaires.attribution}</p>
      </div>
      <div style={{ marginTop: 20 }}>
        <Link className="btn" to="/dashboard">
          Back to dashboard
        </Link>
      </div>
    </main>
  );
}
