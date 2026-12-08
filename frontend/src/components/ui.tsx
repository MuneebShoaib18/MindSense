import { ReactNode } from "react";
import { useState } from "react";
import { go, Route } from "../router";
import { logout } from "../session";
import { SAFETY_TEXT } from "../safetyText";

export function Logo() {
  return (
    <div className="logo" onClick={() => go("login")} style={{ cursor: "pointer" }}>
      <i />
      MindSense
    </div>
  );
}

type NavItem = { label: string; route: Route };
export function Nav({ items, active, user }: { items: NavItem[]; active: Route; user: { initials: string; name: string; dark?: boolean } }) {
  return (
    <div className="nav">
      <Logo />
      <div className="links">
        {items.map((i) => (
          <a key={i.label} className={i.route === active ? "on" : ""} onClick={() => go(i.route)}>
            {i.label}
          </a>
        ))}
      </div>
      <UserMenu user={user} />
    </div>
  );
}

export const participantNav: NavItem[] = [
  { label: "Home", route: "dashboard" },
  { label: "Privacy", route: "privacy" },
];

const LEVEL_CLASS: Record<string, string> = {
  Low: "b-low", Minimal: "b-low", Mild: "b-low", Moderate: "b-mod", "Moderately severe": "b-high",
  High: "b-high", Severe: "b-high", Inconclusive: "b-grey",
};
export function Badge({ children, kind }: { children: ReactNode; kind?: string }) {
  const cls = kind ?? LEVEL_CLASS[String(children)] ?? "b-grey";
  return <span className={`badge ${cls}`}>{children}</span>;
}

export function Toggle({ on, onChange }: { on: boolean; onChange: (v: boolean) => void }) {
  return <span className={`tog${on ? "" : " off"}`} role="switch" aria-checked={on} onClick={() => onChange(!on)} style={{ cursor: "pointer" }} />;
}

// Required safety wording (D-46), always from SAFETY_TEXT.
export function SafetyBar() {
  return (
    <div className="notice notice-bar">
      ⚑
      <span>
        {SAFETY_TEXT.disclaimer} {SAFETY_TEXT.notMonitored}{" "}
        {SAFETY_TEXT.helplines.filter((h) => !SAFETY_TEXT.notMonitored.includes(h.number)).map((h, i) => (
          <b key={h.number}>{i ? " · " : ""}{h.name} {h.number}</b>
        ))}
      </span>
    </div>
  );
}

function UserMenu({ user }: { user: { initials: string; name: string; dark?: boolean } }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="user" style={{ position: "relative", cursor: "pointer" }} onClick={() => setOpen(!open)}>
      <div className="av" style={user.dark ? { background: "var(--ink)" } : undefined}>{user.initials}</div>
      {user.name} <span style={{ fontSize: 10, opacity: 0.6 }}>▼</span>
      {open && (
        <div className="card" style={{ position: "absolute", right: 0, top: 48, padding: 8, minWidth: 160, zIndex: 20, boxShadow: "0 8px 24px rgba(0,0,0,.1)" }}>
          <button className="btn s" style={{ width: "100%", border: 0 }} onClick={() => { logout(); go("login"); }}>Log out</button>
        </div>
      )}
    </div>
  );
}
