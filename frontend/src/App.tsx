import { useEffect, useState } from "react";
import { SAFETY_TEXT } from "./safetyText";

// Phase 1 placeholder: proves the browser can reach the API. Real screens arrive in Phase 4 and later.
export default function App() {
  const [health, setHealth] = useState("checking...");

  useEffect(() => {
    fetch("/api/v1/health")
      .then((r) => r.json())
      .then((d) => setHealth(`API ${d.status}, database ${d.database}`))
      .catch(() => setHealth("API not reachable"));
  }, []);

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 640, margin: "3rem auto", padding: "0 1rem" }}>
      <h1>MindSense</h1>
      <p>Development build. {health}</p>
      <p>{SAFETY_TEXT.disclaimer}</p>
      <p>
        <strong>{SAFETY_TEXT.notMonitored}</strong>
      </p>
    </main>
  );
}
