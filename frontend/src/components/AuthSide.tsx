import { SAFETY_TEXT } from "../safetyText";

// Dark panel beside the Login and Sign Up forms: what MindSense is, and is not.
export default function AuthSide() {
  return (
    <aside className="auth-side on-dark">
      <span className="ring" aria-hidden />
      <h1>
        Check in.
        <br />
        <em>Breathe.</em>
        <br />
        Understand.
      </h1>
      <div className="safety">
        {SAFETY_TEXT.disclaimer} {SAFETY_TEXT.notMonitored}
      </div>
    </aside>
  );
}
