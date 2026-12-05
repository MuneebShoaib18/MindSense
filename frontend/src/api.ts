// Thin client for the MindSense REST API (docs/design/api_contract_v1.md).
// The token is kept in sessionStorage: it disappears when the tab closes, and is never put in a URL.

const BASE = "/api/v1";
const TOKEN_KEY = "ms_token";

export type Role = "PARTICIPANT" | "COUNSELOR" | "ADMIN";
export type AccountStatus = "ACTIVE" | "PENDING" | "DEACTIVATED";

export interface Me {
  userId: string;
  fullName: string;
  email: string;
  role: Role;
  status: AccountStatus;
  inviteCode?: string | null;
}

export interface Consent {
  isGranted: boolean;
  policyVersion: string;
  currentPolicyVersion: string;
  sharingEnabled: boolean;
  counselor: { name: string; institution: string | null; available: boolean } | null;
  escalationPolicy: string;
}

export interface AdminUser {
  id: string;
  fullName: string;
  email: string;
  role: Role;
  status: AccountStatus;
  licenseNo?: string;
  institution?: string;
  inviteCode?: string;
  createdAt: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public fields: { field: string; message: string }[] = [],
  ) {
    super(message);
  }
}

export const tokenStore = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  set: (t: string) => sessionStorage.setItem(TOKEN_KEY, t),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
};

let onUnauthorized: () => void = () => {};
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn;
}

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let res: Response;
  try {
    res = await fetch(BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Cannot reach the server. Check your connection and try again.");
  }
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const e = data?.error ?? {};
    if (res.status === 401 && token) onUnauthorized();
    throw new ApiError(res.status, e.code ?? "HTTP_ERROR", e.message ?? "Something went wrong.", e.fields ?? []);
  }
  return data as T;
}
