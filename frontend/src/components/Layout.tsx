import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { SAFETY_TEXT } from "../safetyText";
import Logo from "./Logo";
import TopStrip from "./TopStrip";

const NAV = {
  PARTICIPANT: [
    { to: "/dashboard", label: "Dashboard" },
    { to: "/checkin", label: "Check-in" },
    { to: "/privacy", label: "Privacy" },
  ],
  COUNSELOR: [{ to: "/counselor", label: "Dashboard" }],
  ADMIN: [{ to: "/admin", label: "Users" }],
} as const;

function initials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0]!.toUpperCase())
    .join("");
}

// The signed-in app frame: top navigation by role, page content, and the fixed disclaimer.
export default function Layout() {
  const { me, logout } = useAuth();
  const navigate = useNavigate();
  if (!me) return null;

  const onLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <>
      <TopStrip />
      <nav className="nav">
        <div className="in">
        <Logo />
        <div className="links">
          {NAV[me.role].map((l) => (
            <NavLink key={l.to} to={l.to} className={({ isActive }) => (isActive ? "on" : "")}>
              {l.label}
            </NavLink>
          ))}
        </div>
        <div className="user">
          <div className="av" aria-hidden>
            {initials(me.fullName)}
          </div>
          <span>{me.fullName}</span>
          <button className="btn sm" onClick={onLogout}>
            Log out
          </button>
        </div>
        </div>
      </nav>
      <Outlet />
      <footer className="footer">{SAFETY_TEXT.disclaimer}</footer>
    </>
  );
}
