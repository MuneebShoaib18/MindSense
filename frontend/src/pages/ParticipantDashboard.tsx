import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type Consent } from "../api";
import { useAuth } from "../auth";
import Eyebrow from "../components/Eyebrow";
import SupportNotice from "../components/SupportNotice";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

// Participant dashboard shell (screen 3). Results and check-ins are wired in Phases 3 and 6.
export default function ParticipantDashboard() {
  const { me } = useAuth();
  const [consent, setConsent] = useState<Consent | null>(null);

  useEffect(() => {
    api<Consent>("GET", "/privacy/consent").then(setConsent).catch(() => setConsent(null));
  }, []);

  return (
    <main className="main">
      <Eyebrow>Your dashboard</Eyebrow>
      <h1>
        {greeting()}, <em>{me?.fullName.split(" ")[0]}</em>
      </h1>
      <div className="sub">Here is a summary of your recent check-ins.</div>
      <SupportNotice />
      {consent && !consent.isGranted && (
        <div className="notice warn" style={{ marginBottom: 18 }}>
          Please review and accept the screening notice before your first check-in. <Link to="/privacy">Go to Privacy</Link>
        </div>
      )}
      <div className="grid cards">
        <div className="card">
          <div className="label">Latest Result</div>
          <div className="empty">No check-ins yet. Your questionnaire scores and preliminary AI estimates will appear here, in separate sections.</div>
        </div>
        <div className="panel on-dark">
          <Eyebrow>New check-in</Eyebrow>
          <h2>
            How are you <em>feeling</em> today?
          </h2>
          <div style={{ fontSize: 15, marginBottom: 18, lineHeight: 1.55 }}>
            Answer 7 short wellbeing prompts by voice or by typing, then the PHQ-8, GAD-7 and PC-PTSD-5 questionnaires.
          </div>
          <button className="btn p" style={{ width: "100%" }} disabled title="Check-ins arrive in the next release">
            Start check-in
          </button>
          <div className="muted" style={{ marginTop: 10 }}>
            Check-ins are not available yet.
          </div>
        </div>
        <div className="card">
          <div className="label">Recent Check-ins</div>
          <div className="empty">Nothing here yet.</div>
        </div>
        <div className="card">
          <div className="label">Privacy & Sharing</div>
          {consent ? (
            <>
              <div className="row" style={{ marginBottom: 12, fontSize: 14 }}>
                <span>Consent given</span>
                <span className={`badge ${consent.isGranted ? "b-low" : "b-grey"}`}>{consent.isGranted ? "Active" : "Not given"}</span>
              </div>
              <div className="row" style={{ marginBottom: 12, fontSize: 14 }}>
                <span>Linked counselor</span>
                <span>{consent.counselor?.name ?? "None"}</span>
              </div>
              <div className="row" style={{ marginBottom: 16, fontSize: 14 }}>
                <span>Sharing results</span>
                <span className={`badge ${consent.sharingEnabled ? "b-low" : "b-grey"}`}>{consent.sharingEnabled ? "On" : "Off"}</span>
              </div>
            </>
          ) : (
            <div className="empty">Loading...</div>
          )}
          <Link className="btn" style={{ width: "100%" }} to="/privacy">
            Manage privacy
          </Link>
        </div>
      </div>
    </main>
  );
}
