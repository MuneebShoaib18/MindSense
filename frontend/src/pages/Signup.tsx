import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import AuthSide from "../components/AuthSide";
import Eyebrow from "../components/Eyebrow";
import PublicNav from "../components/PublicNav";

type RegRole = "PARTICIPANT" | "COUNSELOR";

// Mirrors the server rule (D-48); the server stays the final check.
function passwordProblem(pw: string): string | null {
  if (pw.length < 10 || !/[A-Za-z]/.test(pw) || !/\d/.test(pw))
    return "Use at least 10 characters, including a letter and a number.";
  return null;
}

function strength(pw: string): { pct: number; color: string; label: string } {
  let s = 0;
  if (pw.length >= 10) s++;
  if (pw.length >= 14) s++;
  if (/[A-Za-z]/.test(pw) && /\d/.test(pw)) s++;
  if (/[^A-Za-z0-9]/.test(pw) || (/[a-z]/.test(pw) && /[A-Z]/.test(pw))) s++;
  if (passwordProblem(pw)) return { pct: Math.min(s, 1) * 25, color: "#c0392b", label: "Too weak" };
  return s >= 4 ? { pct: 100, color: "#2f7a45", label: "Strong password" } : { pct: 65, color: "#d38b1f", label: "Fair password" };
}

// UC-01: create an account (SFR-001). Counselors wait for admin approval.
export default function Signup() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [role, setRole] = useState<RegRole>("PARTICIPANT");
  const [form, setForm] = useState({ fullName: "", email: "", password: "", licenseNo: "", institution: "" });
  const [isAdult, setIsAdult] = useState(false);
  const [understands, setUnderstands] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });

  const validate = () => {
    const fe: Record<string, string> = {};
    if (!form.fullName.trim()) fe.fullName = "Enter your full name.";
    if (!/^\S+@\S+\.\S+$/.test(form.email)) fe.email = "Enter a valid email address.";
    const pw = passwordProblem(form.password);
    if (pw) fe.password = pw;
    if (role === "COUNSELOR") {
      if (!form.licenseNo.trim()) fe.licenseNo = "Enter your license number.";
      if (!form.institution.trim()) fe.institution = "Enter your institution.";
    }
    return fe;
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    const fe = validate();
    setFieldErrors(fe);
    if (Object.keys(fe).length) return;
    setBusy(true);
    try {
      const body = {
        fullName: form.fullName.trim(),
        email: form.email.trim(),
        password: form.password,
        role,
        isAdult,
        ...(role === "COUNSELOR" ? { licenseNo: form.licenseNo.trim(), institution: form.institution.trim() } : {}),
      };
      await api("POST", "/auth/register", body);
      if (role === "PARTICIPANT") {
        await login(body.email, body.password);
        navigate("/privacy", { replace: true, state: { welcome: true } });
      } else {
        navigate("/login", {
          replace: true,
          state: { notice: "Account created. An admin will check your license before you can log in." },
        });
      }
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.code === "EMAIL_EXISTS") setFieldErrors({ email: err.message });
        else if (err.fields.length) {
          const fe2: Record<string, string> = {};
          for (const f of err.fields) fe2[f.field || "_"] = f.message.replace(/^Value error, /, "");
          setFieldErrors(fe2);
          if (fe2._) setError(fe2._);
        } else setError(err.message);
      } else setError("Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  const st = strength(form.password);
  const field = (k: keyof typeof form, label: string, type = "text", auto?: string) => (
    <div className="f">
      <label htmlFor={k}>{label}</label>
      <input id={k} type={type} autoComplete={auto} value={form[k]} onChange={set(k)} aria-invalid={!!fieldErrors[k]} />
      {k === "password" && form.password && (
        <>
          <div className="bar">
            <i style={{ width: `${st.pct}%`, background: st.color }} />
          </div>
          <div className="muted" style={{ marginTop: 5 }}>
            {st.label}
          </div>
        </>
      )}
      {fieldErrors[k] && <div className="err">{fieldErrors[k]}</div>}
    </div>
  );

  return (
    <>
      <PublicNav prompt="Already have an account?" to="/login" action="Log in" />
      <div className="auth">
        <AuthSide />
        <div className="auth-form">
        <form className="form" onSubmit={submit} noValidate>
          <Eyebrow>Get started</Eyebrow>
          <h1>Create your account</h1>
          <div className="sub">Choose your role. Participant accounts are active right away.</div>
          <div className="tabs" role="tablist">
            {(["PARTICIPANT", "COUNSELOR"] as const).map((r) => (
              <button key={r} type="button" role="tab" aria-selected={role === r} className={role === r ? "on" : ""} onClick={() => setRole(r)}>
                {r === "PARTICIPANT" ? "Participant" : "Counselor"}
              </button>
            ))}
          </div>
          {error && (
            <div className="alert e" role="alert">
              {error}
            </div>
          )}
          <div className="two">
            {field("fullName", "Full name", "text", "name")}
            {field("email", "Email", "email", "email")}
          </div>
          {field("password", "Password", "password", "new-password")}
          {role === "COUNSELOR" && (
            <>
              <div className="two">
                {field("licenseNo", "License number")}
                {field("institution", "Institution", "text", "organization")}
              </div>
              <div className="notice" style={{ margin: "4px 0 16px", fontSize: 13 }}>
                Counselor accounts are checked by the Admin before you can log in. You will receive an invite code to share with
                participants after approval.
              </div>
            </>
          )}
          <label className="check">
            <input type="checkbox" checked={isAdult} onChange={(e) => setIsAdult(e.target.checked)} />I confirm that I am 18 years of age
            or older
          </label>
          <label className="check" style={{ marginBottom: 22 }}>
            <input type="checkbox" checked={understands} onChange={(e) => setUnderstands(e.target.checked)} />I understand MindSense is a
            screening tool and not a medical diagnosis
          </label>
          <button className="btn p" style={{ width: "100%", padding: 12 }} disabled={busy || !isAdult || !understands}>
            {busy ? "Creating account..." : "Create account"}
          </button>
        </form>
        </div>
      </div>
    </>
  );
}
