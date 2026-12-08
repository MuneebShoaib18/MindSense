import { useState } from "react";
import { Nav, participantNav, Toggle } from "../components/ui";
import { demoCounselor, demoUser } from "../demoData";

export default function Privacy() {
  const [sharing, setSharing] = useState(true);
  const [consent, setConsent] = useState(true);
  const facts: [string, string][] = [["Voice recordings", "Erased < 24h"], ["Answers & results", "While consented"], ["Who sees results", sharing ? "You + counselor" : "Only you"]];
  return (
    <div className="frame">
      <Nav items={participantNav} active="privacy" user={{ initials: demoUser.initials, name: demoUser.first }} />
      <div className="main">
        <h1>Your data, <em>your call.</em></h1>
        <div className="sub">Changes apply instantly.</div>
        <div className="grid" style={{ gridTemplateColumns: "1.3fr 1fr" }}>
          <div className="card">
            <div className="label">Counselor sharing</div>
            <div className="row" style={{ background: "var(--paper)", borderRadius: 16, padding: 16, marginBottom: 18 }}>
              <span style={{ display: "flex", gap: 12, alignItems: "center" }}><span className="av" style={{ background: "var(--pine-2)" }}>{demoCounselor.initials}</span><span><b>{demoCounselor.name}</b><br /><span className="muted">{demoCounselor.org} · Verified</span></span></span>
              <Toggle on={sharing} onChange={setSharing} />
            </div>
            <div className="f" style={{ margin: 0 }}><label>Change counselor</label><div style={{ display: "flex", gap: 10 }}><input className="inp" placeholder="Invite code" /><button className="btn">Link</button></div></div>
          </div>
          <div className="card dark">
            <div className="label">What happens to it</div>
            {facts.map(([k, v], i) => (
              <div key={k} className="row" style={{ padding: "14px 0", borderBottom: i < facts.length - 1 ? "1px solid rgba(245,239,228,.15)" : 0 }}>
                <span>{k}</span><span style={{ fontFamily: "var(--serif)", fontSize: 20 }}>{v}</span>
              </div>
            ))}
          </div>
          <div className="card"><div className="row"><span><b>Screening consent</b><br /><span className="muted">v1.2 · Nov 2, 2026</span></span><Toggle on={consent} onChange={setConsent} /></div></div>
          <div className="card" style={{ background: "var(--brick-bg)", borderColor: "transparent" }}>
            <div className="row"><span><b style={{ color: "var(--brick)" }}>Delete account</b><br /><span className="muted">Permanent. Everything goes.</span></span><button className="btn d">Delete</button></div>
          </div>
        </div>
      </div>
    </div>
  );
}
