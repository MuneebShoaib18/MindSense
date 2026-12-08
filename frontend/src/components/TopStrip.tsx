import { SAFETY_TEXT } from "../safetyText";

// Thin strip above the navigation: helplines are visible on every screen (safety requirement).
export default function TopStrip() {
  return (
    <div className="strip">
      <div className="in">
        <span>
          <b>Need urgent help?</b>{" "}
          {SAFETY_TEXT.helplines.map((h, i) => (
            <span key={h.number}>
              {i > 0 && " · "}
              {h.name}: <b>{h.number}</b>
            </span>
          ))}
        </span>
        <span>{SAFETY_TEXT.disclaimer}</span>
      </div>
    </div>
  );
}
