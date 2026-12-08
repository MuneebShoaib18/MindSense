import { FormEvent, useState } from "react";
import { toast } from "../components/toast";
import { login } from "../session";
import { go } from "../router";

export default function Login() {
  // Preview: real authentication arrives in Phase 2.
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!email.includes("@") || !password) return toast("Enter your email and password.");
    const s = login(email);
    go(s.role === "Admin" ? "admin" : "dashboard");
  };
  return (
    <div className="frame" style={{ display: "flex" }}>
      <div className="auth-left" style={{ width: "50%", minHeight: "100vh", background: "var(--pine)", color: "var(--paper)", padding: "48px 56px", display: "flex", flexDirection: "column", position: "relative", overflow: "hidden" }}>
        <div className="logo" style={{ position: "relative" }}><i style={{ background: "var(--paper)" }} />MindSense</div>
        <span style={blob(340, "var(--apricot)", { right: -90, top: 90, opacity: 0.9 })} />
        <span style={blob(200, "#B98AB9", { right: 150, top: 250, opacity: 0.85 })} />
        <span style={{ ...blob(120, "transparent", { right: 60, top: 430 }), border: "2px solid var(--sage)" }} />
        <div style={{ fontFamily: "var(--serif)", fontSize: 76, lineHeight: 0.98, letterSpacing: "-.03em", marginTop: "auto", position: "relative" }}>
          Check in.<br /><em style={{ color: "var(--apricot)" }}>Breathe.</em><br />Understand.
        </div>
        <div style={{ fontSize: 12, opacity: 0.65, marginTop: 28, position: "relative" }}>Preliminary screening · Not a medical diagnosis · Not an emergency service</div>
      </div>
      <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", padding: 24 }}>
        <form style={{ width: 400, maxWidth: "100%" }} onSubmit={submit}>
          <h1>Welcome back</h1>
          <div className="sub">Good to see you.</div>
          <div className="f"><label>Email</label><input className="inp" type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
          <div className="f"><label>Password</label><input className="inp" type="password" placeholder="••••••••" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
          <div className="row" style={{ margin: "2px 0 24px", fontSize: 13, color: "var(--ink-2)" }}>
            <label style={{ display: "flex", gap: 8 }}><input type="checkbox" style={{ width: "auto" }} /> Stay signed in</label>
            <a style={{ color: "var(--plum)", fontWeight: 600, cursor: "pointer" }} onClick={() => toast("Password reset arrives with accounts (Phase 2).")}>Forgot?</a>
          </div>
          <button className="btn k" style={{ width: "100%", padding: 14 }}>Log in</button>
          <div className="muted" style={{ textAlign: "center", marginTop: 22 }}>
            New here? <a style={{ color: "var(--plum)", fontWeight: 600, cursor: "pointer" }} onClick={() => go("signup")}>Create an account</a>
          </div>
          <div className="muted" style={{ textAlign: "center", marginTop: 10 }}>
            Preview: <a style={{ cursor: "pointer", textDecoration: "underline" }} onClick={() => { login("admin@mindsense.local"); go("admin"); }}>admin view</a>
          </div>
        </form>
      </div>
    </div>
  );
}

function blob(size: number, bg: string, pos: Record<string, number>) {
  return { position: "absolute" as const, width: size, height: size, borderRadius: "50%", background: bg, ...pos };
}
