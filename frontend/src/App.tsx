import { useEffect, useState } from "react";
import { useRoute } from "./router";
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

  const Screen = { login: Login, signup: Signup, dashboard: Dashboard, privacy: Privacy, admin: Admin }[route];
  return (
    <>
      <Screen />
      <div className="devbar">{health}</div>
    </>
  );
}
