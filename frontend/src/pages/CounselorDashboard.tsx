import { useState } from "react";
import { useAuth } from "../auth";
import Eyebrow from "../components/Eyebrow";

// Counselor dashboard shell (screen 8). Notifications and cases are wired in a later phase.
export default function CounselorDashboard() {
  const { me } = useAuth();
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    if (!me?.inviteCode) return;
    await navigator.clipboard?.writeText(me.inviteCode).catch(() => {});
    setCopied(true);
  };

  return (
    <main className="main">
      <h1>
        Welcome, <em>{me?.fullName.split(" ")[0]}</em>
      </h1>
      <div className="sub">Only participants who share with you appear here.</div>
      {/* Fixed note required on the counselor dashboard (D-46). */}
      <div className="notice" style={{ marginBottom: 18 }}>
        Participants are told MindSense is not monitored in real time. Follow your institution's own procedures for urgent concerns.
      </div>
      <div className="grid cards">
        <div className="card">
          <div className="label">Notifications</div>
          <div className="empty">No notifications yet.</div>
          <div className="label" style={{ marginTop: 16 }}>
            Participants
          </div>
          <div className="empty">None yet.</div>
        </div>
        <div className="panel on-dark">
          <Eyebrow>Your invite code</Eyebrow>
          <div className="code" style={{ marginBottom: 10 }}>
            {me?.inviteCode ?? "Not available"}
          </div>
          <div className="muted" style={{ marginBottom: 14, lineHeight: 1.5 }}>
            Participants enter it under Privacy.
          </div>
          <button className="btn p" onClick={copy} disabled={!me?.inviteCode}>
            {copied ? "Copied" : "Copy code"}
          </button>
        </div>
      </div>
    </main>
  );
}
