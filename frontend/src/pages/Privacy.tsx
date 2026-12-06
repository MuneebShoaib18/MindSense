import { useEffect, useState, type FormEvent } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { api, ApiError, type Consent } from "../api";
import { useAuth } from "../auth";
import Eyebrow from "../components/Eyebrow";
import Toggle from "../components/Toggle";

// Consent & Privacy Settings (screen 4; UC-03). Every change is saved on the server at once.
export default function Privacy() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const welcome = (useLocation().state as { welcome?: boolean } | null)?.welcome;
  const [c, setC] = useState<Consent | null>(null);
  const [code, setCode] = useState("");
  const [msg, setMsg] = useState<{ kind: "ok" | "e"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState("");

  useEffect(() => {
    api<Consent>("GET", "/privacy/consent").then(setC).catch((e) => setMsg({ kind: "e", text: e.message }));
  }, []);

  const run = async (fn: () => Promise<Consent>, ok: string) => {
    setBusy(true);
    setMsg(null);
    try {
      setC(await fn());
      setMsg({ kind: "ok", text: ok });
    } catch (e) {
      setMsg({ kind: "e", text: e instanceof ApiError ? e.message : "Something went wrong." });
    } finally {
      setBusy(false);
    }
  };

  if (!c)
    return (
      <main className="main">
        <h1>Consent & Privacy Settings</h1>
        {msg ? <div className="alert e">{msg.text}</div> : <div className="empty">Loading...</div>}
      </main>
    );

  const setConsent = (isGranted: boolean) => {
    if (!isGranted && !window.confirm("Withdraw consent? This also turns sharing off and withdraws unseen counselor items.")) return;
    run(
      () => api<Consent>("PUT", "/privacy/consent", { isGranted, policyVersion: c.currentPolicyVersion }),
      isGranted ? "Consent saved." : "Consent withdrawn. Sharing is off.",
    );
  };

  const setSharing = (sharingEnabled: boolean) =>
    run(
      () => api<Consent>("PATCH", "/privacy/sharing", { sharingEnabled }),
      sharingEnabled
        ? "Sharing is on. Your counselor can see your results."
        : "Sharing is off. Your counselor can no longer see your results, and unseen items were withdrawn.",
    );

  const link = (e: FormEvent) => {
    e.preventDefault();
    if (c.counselor && !window.confirm("Link a different counselor? Your current counselor will lose access.")) return;
    run(() => api<Consent>("POST", "/privacy/link", { inviteCode: code.trim(), sharingEnabled: true }), "Counselor linked. Sharing is on.").then(
      () => setCode(""),
    );
  };

  const deleteAccount = async () => {
    setBusy(true);
    try {
      await api("DELETE", "/account", { confirm: true });
      await logout().catch(() => {});
      navigate("/login", { replace: true, state: { notice: "Your account and all your data were deleted." } });
    } catch (e) {
      setMsg({ kind: "e", text: e instanceof ApiError ? e.message : "Something went wrong." });
      setBusy(false);
    }
  };

  const needsReconsent = c.isGranted && c.policyVersion !== c.currentPolicyVersion;

  return (
    <main className="main">
      <Eyebrow>Privacy</Eyebrow>
      <h1>
        Consent & <em>privacy</em> settings
      </h1>
      <div className="sub">You decide who can see your screening results. Changes apply right away.</div>
      {welcome && !c.isGranted && (
        <div className="alert ok">Welcome to MindSense. Please read the screening notice below and give your consent to start.</div>
      )}
      {msg && (
        <div className={`alert ${msg.kind}`} role={msg.kind === "e" ? "alert" : "status"}>
          {msg.text}
        </div>
      )}
      <div className="grid cols">
        <section className="card">
          <div className="label">Consent</div>
          <div style={{ fontSize: 14, lineHeight: 1.55, marginBottom: 12, color: "var(--body)" }}>
            MindSense uses your answers to give a <b>preliminary screening</b>. Validated questionnaires (PHQ-8, GAD-7 and PC-PTSD-5) are
            scored separately from AI estimates, which cover Depression and PTSD only. It is not a medical diagnosis. Your voice recordings
            are encrypted and deleted within 24 hours. All analysis runs on the MindSense server; your answers are never sent to outside AI
            services.
          </div>
          <div className="notice" style={{ fontSize: 13, lineHeight: 1.5, marginBottom: 14 }}>
            {c.escalationPolicy}
          </div>
          <div className="row" style={{ fontSize: 14 }}>
            <span>
              <b>I agree to the screening notice</b>
              <br />
              <span className="muted">
                Policy version {c.isGranted ? c.policyVersion : c.currentPolicyVersion}
                {needsReconsent && " · a new version needs your review"}
              </span>
            </span>
            <Toggle label="I agree to the screening notice" on={c.isGranted && !needsReconsent} disabled={busy} onChange={setConsent} />
          </div>
        </section>

        <section className="card">
          <div className="label">Counselor Sharing</div>
          <form className="f" onSubmit={link}>
            <label htmlFor="code">Counselor invite code</label>
            <div style={{ display: "flex", gap: 10 }}>
              <input id="code" placeholder="MS-XXXXX-XXXXX" value={code} onChange={(e) => setCode(e.target.value)} disabled={!c.isGranted} />
              <button className="btn" disabled={busy || !code.trim() || !c.isGranted}>
                Link
              </button>
            </div>
            {!c.isGranted && <div className="muted" style={{ marginTop: 6 }}>Give consent first to link a counselor.</div>}
          </form>
          {c.counselor ? (
            <div className="row" style={{ border: "1px solid var(--line)", borderRadius: 8, padding: 12, marginBottom: 12 }}>
              <span style={{ fontSize: 14 }}>
                <b>{c.counselor.name}</b>
                <br />
                <span className="muted">{c.counselor.institution} · Verified</span>
              </span>
              <span className={`badge ${c.counselor.available ? "b-low" : "b-grey"}`}>{c.counselor.available ? "Linked" : "Unavailable"}</span>
            </div>
          ) : (
            <div className="empty">No counselor linked.</div>
          )}
          <div className="row" style={{ fontSize: 14 }}>
            <span>
              <b>Share my results with this counselor</b>
              <br />
              <span className="muted">Turn off at any time to stop access</span>
            </span>
            <Toggle label="Share my results" on={c.sharingEnabled} disabled={busy || !c.counselor || !c.isGranted} onChange={setSharing} />
          </div>
        </section>

        <section className="card">
          <div className="label">Your Data</div>
          {[
            ["Voice recordings", "Encrypted, deleted within 24 hours"],
            ["Text answers and results", "Kept until you delete your account"],
            ["Who can see results", c.sharingEnabled ? "You and your linked counselor" : "Only you"],
            ["Admins", "See account details only, never results"],
          ].map(([k, v]) => (
            <div key={k} className="row" style={{ fontSize: 14, marginBottom: 10 }}>
              <span>{k}</span>
              <span className="muted">{v}</span>
            </div>
          ))}
        </section>

        <section className="card" style={{ borderColor: "#f0c3ba" }}>
          <div className="label" style={{ color: "#a3301f" }}>
            Delete Account
          </div>
          <div style={{ fontSize: 14, lineHeight: 1.5, marginBottom: 12, color: "var(--body)" }}>
            Permanently delete your account, check-ins, results and notes. This cannot be undone.
          </div>
          <div className="f">
            <label htmlFor="confirm">Type DELETE to confirm</label>
            <input id="confirm" value={confirmDelete} onChange={(e) => setConfirmDelete(e.target.value)} />
          </div>
          <button className="btn d" disabled={busy || confirmDelete !== "DELETE"} onClick={deleteAccount}>
            Delete my account
          </button>
        </section>
      </div>
    </main>
  );
}
