// Preview-only sample data. Replaced by API calls once Phase 2 (accounts) and Phase 4 (reports) exist.
// AI estimates and questionnaire scores stay separate (D-34); no anxiety ML estimate (D-27).
export const demoUser = { name: "Ayesha Khan", first: "Ayesha", initials: "AK" };
export const demoCounselor = { name: "Sana Malik", initials: "SM", org: "Campus Counseling" };
export const demoLatest = {
  date: "Nov 22",
  ai: [
    { label: "Depression", level: "Moderate" },
    { label: "PTSD", level: "Low" },
  ],
  questionnaires: [
    { name: "PHQ-8", score: 11, max: 24, category: "Moderate", color: "var(--apricot)" },
    { name: "GAD-7", score: 6, max: 21, category: "Mild", color: "var(--pine-2)" },
    { name: "PC-PTSD-5", score: 1, max: 5, category: "Below cut-off", color: "var(--plum)" },
  ],
  phq8Trend: [9, 12, 11, 15, 13, 11],
};
export const demoPending = [
  { name: "Sana Malik", email: "sana.malik@example.edu", license: "PMDC-CP-20417", org: "Campus Counseling Office", date: "Nov 30" },
  { name: "Omar Farooq", email: "omar.farooq@example.org", license: "PMDC-CP-19882", org: "City Wellness Clinic", date: "Dec 1" },
];
export const demoUsers = [
  { name: "Ayesha Khan", role: "Participant", active: true, joined: "Nov 2" },
  { name: "Bilal Ahmed", role: "Participant", active: true, joined: "Nov 5" },
  { name: "Hira Saeed", role: "Counselor", active: true, joined: "Oct 28" },
  { name: "Zain Ali", role: "Participant", active: false, joined: "Oct 20" },
];
