import { FormEvent, useState } from "react";
import { Logo } from "../components/ui";
import { go } from "../router";
import { logout, register } from "../session";
import { toast } from "../components/toast";

export default function Signup() {
  const [role, setRole] = useState<"Participant" | "Counselor">("Participant");
  const [adult, setAdult] = useState(false);
  const [ack, setAck] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.includes("@") || password.length < 8) return toast("Add your name, a valid email and a password of 8+ characters.");
    if (role === "Counselor") {
      register({ name: name.trim(), email, role });
      logout();
      toast("Account created. An admin will verify you before you can log in.");
      return go("login");
    }
    register({ name: name.trim(), email, role });
    go("dashboard");
  };
  return (
    <div className="frame">
      <div className="nav"><Logo /><div className="user"><button className="btn s" onClick={() => go("login")}>Log in</button></div></div>
      <div style={{ display: "flex", justifyContent: "center", padding: "16px 20px 48px" }}>
        <form className="card" style={{ width: 620, maxWidth: "100%", padding: "36px 40px" }} onSubmit={submit}>
          <h1>Join <em>MindSense</em></h1>
          <div className="sub">{role === "Counselor" ? "Counselors are verified before first login." : "Adults 18+ only."}</div>
          <div style={{ display: "flex", background: "var(--paper-2)", borderRadius: 999, padding: 5, marginBottom: 24 }}>
            {(["Participant", "Counselor"] as const).map((r) => (
              <div key={r} onClick={() => setRole(r)} style={{ flex: 1, textAlign: "center", padding: 10, fontSize: 14, fontWeight: 500, borderRadius: 999, cursor: "pointer", ...(role === r ? { background: "var(--ink)", color: "var(--paper)" } : { color: "var(--ink-2)" }) }}>{r}</div>
            ))}
          </div>
          <div className="grid" style={{ gridTemplateColumns: "1fr 1fr", gap: 14 }}>
            <div className="f"><label>Full name</label><input className="inp" value={name} onChange={(e) => setName(e.target.value)} /></div>
            <div className="f"><label>Email</label><input className="inp" type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
          </div>
          <div className="f"><label>Password</label><input className="inp" type="password" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
          {role === "Counselor" && (
            <div className="grid" style={{ gridTemplateColumns: "1fr 1fr", gap: 14 }}>
              <div className="f"><label>License number</label><input className="inp" /></div>
              <div className="f"><label>Institution</label><input className="inp" /></div>
            </div>
          )}
          <div style={{ margin: "8px 0 24px", fontSize: 14 }}>
            <label style={{ display: "flex", gap: 10, marginBottom: 10 }}><input type="checkbox" style={{ width: "auto" }} checked={adult} onChange={(e) => setAdult(e.target.checked)} />I am 18 or older</label>
            <label style={{ display: "flex", gap: 10 }}><input type="checkbox" style={{ width: "auto" }} checked={ack} onChange={(e) => setAck(e.target.checked)} />I understand this is screening, not a medical diagnosis</label>
          </div>
          <button className="btn p" style={{ width: "100%", padding: 14, opacity: adult && ack ? 1 : 0.5 }} disabled={!(adult && ack)}>Create account</button>
        </form>
      </div>
    </div>
  );
}
