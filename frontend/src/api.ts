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

// ---- Check-in (Phase 3) ----

export type Instrument = "WELLBEING" | "PHQ8" | "GAD7" | "PCPTSD5" | "SAFETY";

export interface Item {
  itemCode: string;
  prompt: string;
  answerType: string;
  allowsText: boolean;
  allowsVoice: boolean;
  domain: string | null;
}

export interface Section {
  instrument: Instrument;
  stem: string | null;
  skippable: boolean;
  options: { value: number; label: string }[];
  attribution: string | null;
  items: Item[];
}

export interface CheckinState {
  sessionId: string;
  status: string;
  inputMode: "VOICE" | "TEXT";
  skipped: Instrument[];
  answers: Record<string, number>;
  texts: Record<string, string>;
  audio: Record<string, number>;
  sections: Section[];
}

export interface JobStatus {
  status: "IN_PROGRESS" | "SUBMITTED" | "PROCESSING" | "COMPLETED" | "FAILED" | "CANCELLED";
  resultId: string | null;
  errorCode: string | null;
  attempts: number;
}

export interface QScore {
  status: "SCORED" | "SKIPPED" | "INCOMPLETE";
  total: number | null;
  max: number;
  category?: string | null;
  positiveScreen: boolean | null;
  traumaExposure?: boolean | null;
  cutoffUsed?: number | null;
  limitation?: string;
}

export interface MlEstimate {
  level: "LOW" | "MODERATE" | "HIGH" | "INCONCLUSIVE";
  confidence: string | null;
  reason: string | null;
  factors: { rank: number; modality: string; label: string }[];
}

export interface Result {
  resultId: string;
  createdAt: string;
  inputMode: "VOICE" | "TEXT";
  disclaimer: string;
  notMonitored: string;
  safety: { status: string; crisis: boolean; crisisReasons: string[]; note: string; helplines: { name: string; phone: string }[] };
  alertReasons: string[];
  questionnaires: { phq8: QScore; gad7: QScore; pcptsd5: QScore; attribution: string };
  ml: { label: string; depression: MlEstimate; ptsd: MlEstimate; anxietyNote: string; textSource: string; audioUsed: boolean };
  counselorNotification: { status: string; reason: string | null; counselorName: string | null; accessRevokedAt: string | null };
}

export async function uploadAudio(sessionId: string, itemCode: string, blob: Blob, durationS: number) {
  const form = new FormData();
  const type = blob.type.split(";")[0] || "audio/webm";
  form.append("file", new File([blob], `${itemCode}.webm`, { type }));
  form.append("durationS", durationS.toFixed(2));
  const token = tokenStore.get();
  const res = await fetch(`${BASE}/checkins/${sessionId}/audio/${itemCode}`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: form,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const e = data?.error ?? {};
    throw new ApiError(res.status, e.code ?? "HTTP_ERROR", e.message ?? "Upload failed.");
  }
  return data as { saved: boolean; durationS: number };
}
