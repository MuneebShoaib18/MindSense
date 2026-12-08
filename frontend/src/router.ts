import { useEffect, useState } from "react";

// Tiny hash router so the preview needs no extra dependency. Phase 4 may replace it.
export type Route = "login" | "signup" | "dashboard" | "privacy" | "admin";
const ROUTES: Route[] = ["login", "signup", "dashboard", "privacy", "admin"];

function read(): Route {
  const r = window.location.hash.replace("#/", "") as Route;
  return ROUTES.includes(r) ? r : "login";
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(read());
  useEffect(() => {
    const on = () => setRoute(read());
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}

export const go = (r: Route) => {
  window.location.hash = `/${r}`;
};
