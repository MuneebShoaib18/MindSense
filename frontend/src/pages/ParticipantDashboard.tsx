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
      <h1>
        {greeting()}, <em>{me?.fullName.split(" ")[0]}</em>
      </h1>
      <div className="sub">Welcome back.</div>
      {consent && !consent.isGranted && (
        <div className="notice warn" style={{ marginBottom: 18 }}>
          Accept the screening notice to start. <Link to="/privacy">Review it</Link>
        </div>
      )}
      <div className="grid cards">
        <div className="card">
          <div className="label">Latest result</div>
          <div className="empty">No check-ins yet.</div>
        </div>
        <div className="panel on-dark">
          <Eyebrow>Ready when you are</Eyebrow>
          <h2 style={{ fontSize: 34, lineHeight: 1.1, margin: "18px 0 26px" }}>
            How are you, <em>really?</em>
          </h2>
          <div className="row">
            <Link className="btn p" to="/checkin">
              Start check-in →
            </Link>
            <span className="muted">~10 min</span>
          </div>
        </div>
        <div className="card">
          <div className="label">Recent check-ins</div>
          <div className="empty">Nothing here yet.</div>
        </div>
        <div className="card">
          <div className="label">Sharing</div>
          {consent ? (
            <>
              <div className="row" style={{ marginBottom: 12, fontSize: 14 }}>
                <span>Consent</span>
                <span className={`badge ${consent.isGranted ? "b-low" : "b-grey"}`}>{consent.isGranted ? "Active" : "Not given"}</span>
              </div>
              <div className="row" style={{ marginBottom: 12, fontSize: 14 }}>
                <span>Counselor</span>
                <span>{consent.counselor?.name ?? "None"}</span>
              </div>
              <div className="row" style={{ marginBottom: 16, fontSize: 14 }}>
                <span>Sharing</span>
                <span className={`badge ${consent.sharingEnabled ? "b-low" : "b-grey"}`}>{consent.sharingEnabled ? "On" : "Off"}</span>
              </div>
            </>
          ) : (
            <div className="empty">Loading...</div>
          )}
          <Link className="btn" style={{ width: "100%" }} to="/privacy">
            Manage
          </Link>
        </div>
      </div>
      <div style={{ marginTop: 24 }}>
        <SupportNotice />
      </div>
    </main>
  );
}
