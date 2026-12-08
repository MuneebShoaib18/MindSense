import { useEffect, useState } from "react";

let push: (msg: string) => void = () => {};
export const toast = (msg: string) => push(msg);

export function Toaster() {
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => {
    let t: number;
    push = (m) => { setMsg(m); clearTimeout(t); t = window.setTimeout(() => setMsg(null), 2800); };
  }, []);
  if (!msg) return null;
  return (
    <div style={{ position: "fixed", bottom: 24, left: "50%", transform: "translateX(-50%)", background: "var(--ink)", color: "var(--paper)", padding: "12px 22px", borderRadius: 999, fontSize: 14, fontWeight: 500, boxShadow: "0 8px 24px rgba(0,0,0,.18)", zIndex: 50 }}>
      {msg}
    </div>
  );
}
