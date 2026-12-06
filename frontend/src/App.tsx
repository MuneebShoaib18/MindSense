import type { ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import type { Role } from "./api";
import { AuthProvider, homeFor, useAuth } from "./auth";
import Layout from "./components/Layout";
import Admin from "./pages/Admin";
import CheckIn from "./pages/CheckIn";
import CheckInStatus from "./pages/CheckInStatus";
import CounselorDashboard from "./pages/CounselorDashboard";
import Login from "./pages/Login";
import ParticipantDashboard from "./pages/ParticipantDashboard";
import Privacy from "./pages/Privacy";
import Result from "./pages/Result";
import Signup from "./pages/Signup";

// Client-side guard for navigation only. The server checks the role on every request.
function RequireRole({ role, children }: { role: Role; children: ReactNode }) {
  const { me } = useAuth();
  if (!me) return <Navigate to="/login" replace />;
  if (me.role !== role) return <Navigate to={homeFor(me.role)} replace />;
  return <>{children}</>;
}

function PublicOnly({ children }: { children: ReactNode }) {
  const { me } = useAuth();
  return me ? <Navigate to={homeFor(me.role)} replace /> : <>{children}</>;
}

function AppRoutes() {
  const { me, loading } = useAuth();
  if (loading) return <div className="empty" style={{ padding: 40 }}>Loading...</div>;
  return (
    <Routes>
      <Route path="/login" element={<PublicOnly><Login /></PublicOnly>} />
      <Route path="/signup" element={<PublicOnly><Signup /></PublicOnly>} />
      <Route element={me ? <Layout /> : <Navigate to="/login" replace />}>
        <Route path="/dashboard" element={<RequireRole role="PARTICIPANT"><ParticipantDashboard /></RequireRole>} />
        <Route path="/checkin" element={<RequireRole role="PARTICIPANT"><CheckIn /></RequireRole>} />
        <Route path="/checkins/:id/status" element={<RequireRole role="PARTICIPANT"><CheckInStatus /></RequireRole>} />
        <Route path="/results/:id" element={<RequireRole role="PARTICIPANT"><Result /></RequireRole>} />
        <Route path="/privacy" element={<RequireRole role="PARTICIPANT"><Privacy /></RequireRole>} />
        <Route path="/counselor" element={<RequireRole role="COUNSELOR"><CounselorDashboard /></RequireRole>} />
        <Route path="/admin" element={<RequireRole role="ADMIN"><Admin /></RequireRole>} />
      </Route>
      <Route path="*" element={<Navigate to={me ? homeFor(me.role) : "/login"} replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
