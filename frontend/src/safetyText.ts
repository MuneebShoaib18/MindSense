// Fixed safety wording (D-46). Every screen must import these strings instead of writing its own,
// so the wording can never drift. Must match backend/app/core/config.py.
// Never write wording that suggests someone has responded or is watching (see
// docs/design/frontend_result_states.md, banned phrases).
export const SAFETY_TEXT = {
  disclaimer: "MindSense provides preliminary screening only. It is not a medical diagnosis.",
  notMonitored:
    "MindSense is not monitored in real time. No counselor or emergency team is automatically alerted to respond. If you are in danger, call 1122 now.",
  helplines: [
    { name: "Rescue 1122", number: "1122" },
    { name: "Umang Helpline", number: "0311-7786264" }, // re-verify before release
  ],
} as const;
