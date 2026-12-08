import { useState } from "react";
import { Badge, Nav } from "../components/ui";
import { demoPending, demoUsers } from "../demoData";
import { toast } from "../components/toast";

// Admin sees accounts only, never screening data (hard rule 3).
export default function Admin() {
  const [pending, setPending] = useState(demoPending);
  const [users, setUsers] = useState(demoUsers);
  const [q, setQ] = useState("");
  const shown = users.filter((u) => u.name.toLowerCase().includes(q.toLowerCase()));
  const stats: [string, number, boolean][] = [["Participants", 128, false], ["Counselors", 9, false], ["Awaiting review", pending.length, true]];
  return (
    <div className="frame">
      <Nav items={[{ label: "Users", route: "admin" }]} active="admin" user={{ initials: "AD", name: "Admin", dark: true }} />
      <div className="main">
        <h1>People</h1>
        <div className="sub">Accounts only. Screening data is never visible here.</div>
        <div className="grid" style={{ gridTemplateColumns: "repeat(3,1fr)", marginBottom: 20 }}>
          {stats.map(([k, v, dark]) => (
            <div key={k} className={`card${dark ? " dark" : ""}`}><div className="label">{k}</div><div className="big-num" style={dark ? { color: "var(--apricot)" } : undefined}>{v}</div></div>
          ))}
        </div>
        {pending.length > 0 && (
          <div className="card" style={{ marginBottom: 20 }}>
            <div className="label">Pending counselors</div>
            <table><thead><tr><th>Name</th><th>License</th><th>Institution</th><th>Submitted</th><th /></tr></thead><tbody>
              {pending.map((p) => (
                <tr key={p.email}>
                  <td><b>{p.name}</b><br /><span className="muted">{p.email}</span></td><td>{p.license}</td><td>{p.org}</td><td>{p.date}</td>
                  <td style={{ textAlign: "right" }}>
                    <button className="btn g s" onClick={() => { setPending(pending.filter((x) => x !== p)); toast(`${p.name} approved.`); }}>Approve</button>{" "}
                    <button className="btn d s" onClick={() => { setPending(pending.filter((x) => x !== p)); toast(`${p.name} rejected.`); }}>Reject</button>
                  </td>
                </tr>
              ))}
            </tbody></table>
          </div>
        )}
        <div className="card">
          <div className="row" style={{ marginBottom: 8 }}><div className="label" style={{ margin: 0 }}>All users</div><input className="inp" style={{ width: 260 }} placeholder="Search…" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <table><thead><tr><th>Name</th><th>Role</th><th>Status</th><th>Joined</th><th /></tr></thead><tbody>
            {shown.map((u) => (
              <tr key={u.name}>
                <td>{u.name}</td><td>{u.role}</td>
                <td><Badge kind={!u.active ? "b-grey" : u.role === "Counselor" ? "b-blue" : "b-low"}>{u.active ? "Active" : "Deactivated"}</Badge></td>
                <td>{u.joined}</td>
                <td style={{ textAlign: "right" }}><button className="btn s" onClick={() => setUsers(users.map((x) => (x === u ? { ...x, active: !x.active } : x)))}>{u.active ? "Deactivate" : "Activate"}</button></td>
              </tr>
            ))}
          </tbody></table>
        </div>
      </div>
    </div>
  );
}
