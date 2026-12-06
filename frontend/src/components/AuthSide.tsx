import { SAFETY_TEXT } from "../safetyText";
import Eyebrow from "./Eyebrow";

// Dark panel beside the Login and Sign Up forms: what MindSense is, and is not.
export default function AuthSide() {
  return (
    <aside className="auth-side on-dark">
      <span className="ring" aria-hidden />
      <Eyebrow>Mental health screening</Eyebrow>
      <h1>
        A quiet moment to <em>check in</em> with yourself.
      </h1>
      <p>Short wellbeing prompts and validated questionnaires, answered by voice or by typing, at your own pace.</p>
      <ul>
        <li>
          <i>1</i>
          <span>Questionnaire scores and AI estimates are always shown separately.</span>
        </li>
        <li>
          <i>2</i>
          <span>You decide whether a counselor can see your results, and can stop at any time.</span>
        </li>
        <li>
          <i>3</i>
          <span>Voice recordings are encrypted and deleted within 24 hours.</span>
        </li>
      </ul>
      <div className="safety">
        {SAFETY_TEXT.disclaimer} {SAFETY_TEXT.notMonitored}
      </div>
    </aside>
  );
}
