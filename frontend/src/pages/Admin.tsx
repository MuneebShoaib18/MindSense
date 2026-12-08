import { useCallback, useEffect, useState } from "react";
import { api, ApiError, type AdminUser } from "../api";
import { useAuth } from "../auth";
import Eyebrow from "../components/Eyebrow";

type Action = "APPROVE" | "REJECT" | "ACTIVATE" | "DEACTIVATE";

const roleLabel = (r: string) => r[0] + r.slice(1).toLowerCase();
const date = (s: string) => new Date(s).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
const STATUS_BADGE: Record<string, string> = { ACTIVE: "b-low", PENDING: "b-mod", DEACTIVATED: "b-grey" };

// Admin User Management (screen 9; UC-09). Account data only: no answers, results or notes.
export default function Admin() {
  const { me } = useAuth();
  const [pending, setPending] = useState<AdminUser[]>([]);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [search, setSearch] = useState("");
  const [role, setRole] = useState("");
  const [msg, setMsg] = useState<{ kind: "ok" | "e"; text: string } | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    const q = new URLSearchParams();
    if (search.trim()) q.set("search", search.trim());
    if (role) q.set("role", role);
    try {
      const [p, all] = await Promise.all([
        api<{ users: AdminUser[] }>("GET", "/admin/users?role=COUNSELOR&status=PENDING"),
        api<{ users: AdminUser[] }>("GET", `/admin/users?${q}`),
      ]);
      setPending(p.users);
      setUsers(all.users);
    } catch (e) {
      setMsg({ kind: "e", text: e instanceof ApiError ? e.message : "Could not load users." });
    }
  }, [search, role]);

  useEffect(() => {
    const t = setTimeout(load, 250); // small delay so typing in search does not send a request per key
    return () => clearTimeout(t);
  }, [load]);

  const act = async (u: AdminUser, action: Action) => {
    if ((action === "REJECT" || action === "DEACTIVATE") && !window.confirm(`${roleLabel(action)} ${u.fullName}?`)) return;
    setBusyId(u.id);
    setMsg(null);
    try {
      const out = await api<AdminUser>("PATCH", `/admin/users/${u.id}`, { action });
      setMsg({
        kind: "ok",
        text:
          action === "APPROVE"
            ? `${u.fullName} approved. Invite code: ${out.inviteCode}`
            : `${u.fullName} is now ${out.status.toLowerCase()}.`,
      });
      await load();
    } catch (e) {
      setMsg({ kind: "e", text: e instanceof ApiError ? e.message : "Something went wrong." });
    } finally {
      setBusyId(null);
    }
  };

  return (
    <main className="main">
      <Eyebrow>Administration</Eyebrow>
      <h1>
        User <em>management</em>
      </h1>
      <div className="sub">Verify counselor accounts and manage user status. Screening answers, results and notes are not visible to admins.</div>
      {msg && (
        <div className={`alert ${msg.kind}`} role={msg.kind === "e" ? "alert" : "status"}>
          {msg.text}
        </div>
      )}

      <section className="card" style={{ marginBottom: 18 }}>
        <div className="label">
          Pending Counselors {pending.length > 0 && <span className="badge b-high">{pending.length}</span>}
        </div>
        {pending.length === 0 ? (
          <div className="empty">No counselors are waiting for approval.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>License number</th>
                  <th>Institution</th>
                  <th>Submitted</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {pending.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <b>{u.fullName}</b>
                    </td>
                    <td>{u.email}</td>
                    <td>{u.licenseNo}</td>
                    <td>{u.institution}</td>
                    <td>{date(u.createdAt)}</td>
                    <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                      <button className="btn g sm" disabled={busyId === u.id} onClick={() => act(u, "APPROVE")}>
                        Approve
                      </button>{" "}
                      <button className="btn d sm" disabled={busyId === u.id} onClick={() => act(u, "REJECT")}>
                        Reject
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card">
        <div className="row" style={{ marginBottom: 12, flexWrap: "wrap" }}>
          <div className="label" style={{ margin: 0 }}>
            All Users
          </div>
          <div style={{ display: "flex", gap: 10 }}>
            <input
              style={{ width: 240 }}
              placeholder="Search by name or email..."
              aria-label="Search users"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <select className="inp" style={{ width: 150 }} aria-label="Filter by role" value={role} onChange={(e) => setRole(e.target.value)}>
              <option value="">All roles</option>
              <option value="PARTICIPANT">Participant</option>
              <option value="COUNSELOR">Counselor</option>
              <option value="ADMIN">Admin</option>
            </select>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Status</th>
                <th>Joined</th>
                <th style={{ textAlign: "right" }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{u.fullName}</td>
                  <td>{u.email}</td>
                  <td>{roleLabel(u.role)}</td>
                  <td>
                    <span className={`badge ${STATUS_BADGE[u.status]}`}>{roleLabel(u.status)}</span>
                  </td>
                  <td>{date(u.createdAt)}</td>
                  <td style={{ textAlign: "right" }}>
                    {u.id === me?.userId ? (
                      <span className="muted">You</span>
                    ) : u.status === "DEACTIVATED" ? (
                      <button className="btn sm" disabled={busyId === u.id} onClick={() => act(u, "ACTIVATE")}>
                        Activate
                      </button>
                    ) : u.status === "ACTIVE" ? (
                      <button className="btn sm" disabled={busyId === u.id} onClick={() => act(u, "DEACTIVATE")}>
                        Deactivate
                      </button>
                    ) : (
                      <span className="muted">Pending</span>
                    )}
                  </td>
                </tr>
              ))}
              {users.length === 0 && (
                <tr>
                  <td colSpan={6} className="empty">
                    No users match.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
