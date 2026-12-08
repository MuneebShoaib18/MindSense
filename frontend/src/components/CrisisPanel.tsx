import { useEffect, useState } from "react";
import { api, type Consent } from "../api";
import { SAFETY_TEXT } from "../safetyText";

// Crisis panel (frontend_result_states §1 and §5; D-43, D-46). Shown at once, whatever the sharing
// setting. Order is fixed: supportive message, helplines, the "not monitored" sentence, then the
// sharing line. Never implies that anyone is watching or will respond.
export default function CrisisPanel({ onClose }: { onClose: () => void }) {
  const [consent, setConsent] = useState<Consent | null>(null);
  useEffect(() => {
    api<Consent>("GET", "/privacy/consent").then(setConsent).catch(() => {});
  }, []);

  const sharingLine =
    consent?.sharingEnabled && consent.counselor
      ? consent.counselor.available
        ? `Because you share results, an item will be placed on ${consent.counselor.name}'s MindSense dashboard after you submit. This is not an emergency alert, and your counselor may not see it for some time.`
        : "Your linked counselor isn't available right now, so they won't be notified. Please use the helplines or contact your counseling office."
      : "Your results are not shared with a counselor, so no counselor will be notified. You can change this in Privacy Settings.";

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-labelledby="crisis-title">
      <div className="crisis">
        <h2 id="crisis-title">You don't have to face this alone</h2>
        <p>Thank you for telling us. What you're feeling matters, and talking to someone can help. Please reach out now:</p>
        <div className="helplines">
          {SAFETY_TEXT.helplines.map((h) => (
            <a key={h.number} className="helpline" href={`tel:${h.number.replace(/-/g, "")}`}>
              <span>{h.name}</span>
              <b>{h.number}</b>
            </a>
          ))}
        </div>
        <p className="strong">{SAFETY_TEXT.notMonitored}</p>
        <p className="muted">{sharingLine}</p>
        <div className="row" style={{ marginTop: 18, justifyContent: "flex-end" }}>
          <button className="btn p" onClick={onClose}>
            Continue
          </button>
        </div>
      </div>
    </div>
  );
}
