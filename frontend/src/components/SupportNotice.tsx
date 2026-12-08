import { SAFETY_TEXT } from "../safetyText";

// Disclaimer, helplines and the "not monitored" sentence (D-46). Wording comes only from safetyText.ts.
export default function SupportNotice() {
  return (
    <div className="notice" style={{ marginBottom: 18, lineHeight: 1.5 }}>
      {SAFETY_TEXT.disclaimer} Urgent help:{" "}
      {SAFETY_TEXT.helplines.map((h, i) => (
        <span key={h.number}>
          {i > 0 && " · "}
          <b>
            {h.name.includes(h.number) ? h.name : `${h.name} ${h.number}`}
          </b>
        </span>
      ))}
      .<br />
      <span className="muted">{SAFETY_TEXT.notMonitored}</span>
    </div>
  );
}
