import { useState } from "react";
import { Nav, participantNav, Toggle } from "../components/ui";
import { demoCounselor } from "../demoData";
import { deleteAccount, Session } from "../session";
import { toast } from "../components/toast";
import { go } from "../router";

export default function Privacy({ user }: { user: Session }) {
  const [code, setCode] = useState("");
  const [sharing, setSharing] = useState(true);
  const [consent, setConsent] = useState(true);
  const facts: [string, string][] = [["Voice recordings", "Erased < 24h"], ["Answers & results", "While consented"], ["Who sees results", sharing ? "You + counselor" : "Only you"]];
  return (
    <div className="frame">
      <Nav items={participantNav} active="privacy" user={{ initials: user.initials, name: user.first }} />
      <div className="main">
        <h1>Your data, <em>your call.</em></h1>
        <div className="sub">Changes apply instantly.</div>
        <div className="grid" style={{ gridTemplateColumns: "1.3fr 1fr" }}>
          <div className="card">
            <div className="label">Counselor sharing</div>
            <div className="row" style={{ background: "var(--paper)", borderRadius: 16, padding: 16, marginBottom: 18 }}>
              <span style={{ display: "flex", gap: 12, alignItems: "center" }}><span className="av" style={{ background: "var(--pine-2)" }}>{demoCounselor.initials}</span><span><b>{demoCounselor.name}</b><br /><span className="muted">{demoCounselor.org} · Verified</span></span></span>
              <Toggle on={sharing} onChange={(v) => { setSharing(v); toast(v ? "Sharing on." : "Sharing off. Your counselor can no longer see results."); }} />
            </div>
            <div className="f" style={{ margin: 0 }}><label>Change counselor</label><div style={{ display: "flex", gap: 10 }}><input className="inp" placeholder="Invite code, e.g. MS-7Q4K-2D" value={code} onChange={(e) => setCode(e.target.value)} /><button className="btn" onClick={() => { toast(/^MS-[A-Z0-9]{4}-[A-Z0-9]{2}$/i.test(code.trim()) ? "Counselor linking arrives in Phase 2." : "That code doesn't look right. Format: MS-XXXX-XX"); }}>Link</button></div></div>
          </div>
          <div className="card dark">
            <div className="label">What happens to it</div>
            {facts.map(([k, v], i) => (
              <div key={k} className="row" style={{ padding: "14px 0", borderBottom: i < facts.length - 1 ? "1px solid rgba(245,239,228,.15)" : 0 }}>
                <span>{k}</span><span style={{ fontFamily: "var(--serif)", fontSize: 20 }}>{v}</span>
              </div>
            ))}
          </div>
          <div className="card"><div className="row"><span><b>Screening consent</b><br /><span className="muted">v1.2 · Nov 2, 2026</span></span><Toggle on={consent} onChange={(v) => { setConsent(v); toast(v ? "Consent given." : "Consent withdrawn. New check-ins are paused."); }} /></div></div>
          <div className="card" style={{ background: "var(--brick-bg)", borderColor: "transparent" }}>
            <div className="row"><span><b style={{ color: "var(--brick)" }}>Delete account</b><br /><span className="muted">Permanent. Everything goes.</span></span><button className="btn d" onClick={() => { if (window.confirm("Delete your account and all your data? This cannot be undone.")) { deleteAccount(); go("login"); } }}>Delete</button></div>
          </div>
        </div>
      </div>
    </div>
  );
}
