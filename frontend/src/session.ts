// Preview-only session kept in localStorage until real accounts exist (Phase 2).
// Never store passwords here.
export type Session = { name: string; first: string; initials: string; email: string; role: "Participant" | "Counselor" | "Admin" };
type Account = { name: string; email: string; role: Session["role"] };

const ACCOUNTS = "ms_preview_accounts";
const SESSION = "ms_preview_session";

const accounts = (): Record<string, Account> => JSON.parse(localStorage.getItem(ACCOUNTS) || "{}");

function nameFromEmail(email: string) {
  return email.split("@")[0].split(/[._\-\d]+/).filter(Boolean).map((p) => p[0].toUpperCase() + p.slice(1)).join(" ") || "Friend";
}

function toSession(a: Account): Session {
  const parts = a.name.trim().split(/\s+/);
  const initials = (parts[0][0] + (parts[1]?.[0] ?? "")).toUpperCase();
  return { ...a, first: parts[0], initials };
}

export function register(a: Account): Session {
  const all = accounts();
  all[a.email.toLowerCase()] = a;
  localStorage.setItem(ACCOUNTS, JSON.stringify(all));
  return login(a.email);
}

export function login(email: string): Session {
  const key = email.trim().toLowerCase();
  const a = accounts()[key] ?? { name: nameFromEmail(key), email: key, role: key.startsWith("admin") ? "Admin" : "Participant" };
  const s = toSession(a);
  localStorage.setItem(SESSION, JSON.stringify(s));
  return s;
}

export const currentSession = (): Session | null => JSON.parse(localStorage.getItem(SESSION) || "null");

export function logout() {
  localStorage.removeItem(SESSION);
}

export function deleteAccount() {
  const s = currentSession();
  if (s) {
    const all = accounts();
    delete all[s.email];
    localStorage.setItem(ACCOUNTS, JSON.stringify(all));
  }
  logout();
}
