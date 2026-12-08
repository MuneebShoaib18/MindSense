import { useEffect, useState } from "react";
import { go, useRoute } from "./router";
import { currentSession } from "./session";
import { Toaster } from "./components/toast";
import Login from "./screens/Login";
import Signup from "./screens/Signup";
import Dashboard from "./screens/Dashboard";
import Privacy from "./screens/Privacy";
import Admin from "./screens/Admin";

// UI preview with sample data (D-48). Screens connect to the API in Phases 2 and 4.
export default function App() {
  const route = useRoute();
  const [health, setHealth] = useState("checking API…");

  useEffect(() => {
    fetch("/api/v1/health")
      .then((r) => r.json())
      .then((d) => setHealth(`API ${d.status} · DB ${d.database}`))
      .catch(() => setHealth("API offline · preview data"));
  }, []);

  const user = currentSession();
  const needsLogin = !user && (route === "dashboard" || route === "privacy" || route === "admin");
  useEffect(() => { if (needsLogin) go("login"); }, [needsLogin]);

  let screen;
  if (route === "signup") screen = <Signup />;
  else if (!user || route === "login") screen = <Login />;
  else if (route === "admin" || user.role === "Admin") screen = user.role === "Admin" ? <Admin /> : <Dashboard user={user} />;
  else if (route === "privacy") screen = <Privacy user={user} />;
  else screen = <Dashboard user={user} />;
  return (
    <>
      {screen}
      <Toaster />
      <div className="devbar">{health}</div>
    </>
  );
}
