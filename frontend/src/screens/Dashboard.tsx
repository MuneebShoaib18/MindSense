import { useState } from "react";
import { Badge, Nav, participantNav, SafetyBar, Toggle } from "../components/ui";
import { demoCounselor, demoLatest } from "../demoData";
import { Session } from "../session";
import { toast } from "../components/toast";
import { go } from "../router";

const greeting = () => { const h = new Date().getHours(); return h < 12 ? "Morning" : h < 18 ? "Afternoon" : "Evening"; };

export default function Dashboard({ user }: { user: Session }) {
  const [sharing, setSharing] = useState(true);
  const maxTrend = 24;
  return (
    <div className="frame">
      <Nav items={participantNav} active="dashboard" user={{ initials: user.initials, name: user.first }} />
      <div className="main">
        <h1>{greeting()}, <em>{user.first}.</em></h1>
        <div className="sub">Last check-in · {demoLatest.date}</div>
        <div className="grid" style={{ gridTemplateColumns: "1.25fr 1fr 1fr" }}>
          <div className="card dark" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", minHeight: 250 }}>
            <div className="label">Ready when you are</div>
            <h2 style={{ fontFamily: "var(--serif)", fontWeight: 400, fontSize: 34, lineHeight: 1.1 }}>How are you,<br />really?</h2>
            <div className="row"><button className="btn p" onClick={() => toast("The check-in flow is coming in a later phase.")}>Start check-in →</button><span style={{ fontSize: 13, opacity: 0.75 }}>~6 min</span></div>
          </div>
          <div className="card">
            <div className="row"><div className="label" style={{ margin: 0 }}>AI estimate</div><Badge kind="b-grey">Preliminary</Badge></div>
            {demoLatest.ai.map((a, i) => (
              <div key={a.label} className="row" style={{ alignItems: "flex-end", padding: "14px 0", borderBottom: i ? 0 : "1px solid #EFE7D8" }}>
                <div><div className="muted">{a.label}</div><b style={{ fontFamily: "var(--serif)", fontWeight: 400, fontSize: 24 }}>{a.level}</b></div>
                <Badge>{a.level}</Badge>
              </div>
            ))}
          </div>
          <div className="card">
            <div className="label">Questionnaires</div>
            {demoLatest.questionnaires.map((q) => (
              <div key={q.name} style={{ padding: "10px 0" }}>
                <div className="row"><span>{q.name} <span className="muted">· {q.score}/{q.max}</span></span><Badge kind={q.category === "Below cut-off" ? "b-grey" : undefined}>{q.category}</Badge></div>
                <div style={{ height: 6, borderRadius: 3, background: "var(--paper-2)", marginTop: 8 }}>
                  <i style={{ display: "block", height: "100%", borderRadius: 3, width: `${(q.score / q.max) * 100}%`, background: q.color }} />
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="grid" style={{ gridTemplateColumns: "1.6fr 1fr", marginTop: 20 }}>
          <div className="card">
            <div className="label">PHQ-8 over time <span style={{ textTransform: "none", letterSpacing: 0, fontWeight: 400 }}>· sample data</span></div>
            <div style={{ display: "flex", alignItems: "flex-end", gap: 8, height: 110, marginTop: 20 }}>
              {demoLatest.phq8Trend.map((v, i, arr) => (
                <i key={i} title={`${v}/24`} style={{ flex: 1, height: `${(v / maxTrend) * 100}%`, borderRadius: "8px 8px 3px 3px", background: i === arr.length - 1 ? "var(--apricot)" : "var(--sage)" }} />
              ))}
            </div>
          </div>
          <div className="card">
            <div className="label">Sharing</div>
            <div className="row" style={{ marginBottom: 18 }}>
              <span style={{ display: "flex", gap: 10, alignItems: "center" }}><span className="av" style={{ background: "var(--pine-2)" }}>{demoCounselor.initials}</span><b>{demoCounselor.name}</b></span>
              <Toggle on={sharing} onChange={(v) => { setSharing(v); toast(v ? "Sharing on." : "Sharing off. Your counselor can no longer see results."); }} />
            </div>
            <button className="btn s" onClick={() => go("privacy")}>Manage</button>
          </div>
        </div>
        <SafetyBar />
      </div>
    </div>
  );
}
