import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ApiError } from "../api";
import { homeFor, useAuth } from "../auth";
import AuthSide from "../components/AuthSide";
import Eyebrow from "../components/Eyebrow";
import PublicNav from "../components/PublicNav";

// UC-02: log in with email and password.
export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const notice = (useLocation().state as { notice?: string } | null)?.notice;
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const me = await login(email, password);
      navigate(homeFor(me.role), { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PublicNav prompt="New to MindSense?" to="/signup" action="Create account" />
      <div className="auth">
        <AuthSide />
        <div className="auth-form">
        <form className="form narrow" onSubmit={submit} noValidate>
          <Eyebrow>Welcome back</Eyebrow>
          <h1>Log in</h1>
          <div className="sub">Enter your email and password to continue.</div>
          {notice && <div className="alert ok">{notice}</div>}
          {error && (
            <div className="alert e" role="alert">
              {error}
            </div>
          )}
          <div className="f">
            <label htmlFor="email">Email</label>
            <input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div className="f">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          <button className="btn p" style={{ width: "100%", padding: 12, marginTop: 6 }} disabled={busy || !email || !password}>
            {busy ? "Logging in..." : "Log in"}
          </button>
          <p className="muted" style={{ marginTop: 18 }}>
            Don't have an account? <Link to="/signup">Sign up</Link>
          </p>
        </form>
        </div>
      </div>
    </>
  );
}
