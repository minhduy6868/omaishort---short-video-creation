import type {
  CaptionPreset,
  CharacterBibleData,
  Job,
  JobStorageInfo,
  StoryDraft,
  StoryStructureData,
  VideoBlueprint,
  ViralPreset,
  ViralScoreResult,
} from "./types";

export type VoiceOption = { id: string; language: string; label: string };

export type BillingSnapshot = {
  plan_code: string;
  status: string;
  credits_remaining: number;
  credits_total: number;
  ends_at: string;
};

export type AuthUser = {
  id: string;
  email: string;
  display_name: string | null;
  role: string;
  billing?: BillingSnapshot | null;
};

export type BillingPlan = {
  code: string;
  name: string;
  credits: number;
  period_days: number;
  price_vnd: number;
  active: boolean;
  features?: { kinds?: string[] } | null;
};

export type BankInfo = {
  bank_name?: string | null;
  bank_account?: string | null;
  bank_holder?: string | null;
  bank_bin?: string | null;
  paypal_email?: string | null;
  usdt_bep20?: string | null;
  usdt_network?: string | null;
  transfer_note?: string;
  sepay_enabled?: boolean;
  paypal_rest?: boolean;
  vnd_per_usd?: number;
};

export type PaymentMethod = {
  id: "bank" | "paypal" | "usdt" | string;
  label: string;
  amount: number;
  amount_label: string;
  currency: string;
  qr_url?: string | null;
  pay_url?: string | null;
  account?: string | null;
  holder?: string | null;
  bank_name?: string | null;
  network?: string | null;
  note?: string | null;
  oauth?: boolean;
  uri?: string | null;
};

export type PaymentOrder = {
  id: string;
  user_id: string;
  plan_code: string;
  amount_vnd: number;
  amount_usd?: string;
  payment_methods?: PaymentMethod[];
  status: string;
  created_at: string;
  updated_at?: string;
  paid_at?: string | null;
  admin_note?: string | null;
  user_email?: string | null;
  reference_code?: string | null;
  transfer_content?: string | null;
  expires_at?: string | null;
  provider?: string | null;
  qr_url?: string | null;
  paid_amount_vnd?: number | null;
};

export type CreditLedgerRow = {
  id: string;
  user_id: string;
  job_id?: string | null;
  delta: number;
  reason: string;
  note?: string | null;
  created_at: string;
};

export class ApiError extends Error {
  status: number;
  billing?: BillingSnapshot | null;

  constructor(message: string, status: number, billing?: BillingSnapshot | null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.billing = billing ?? null;
  }
}

export type AttachmentRow = {
  id: string;
  kind: string;
  filename: string;
  mime: string;
  byte_size: number;
  sha256: string;
  created_at: string;
};

type AuthPayload = {
  user: AuthUser;
  access_token: string;
  token_type: string;
  expires_in: number;
  refresh_token: string;
};

let accessToken: string | null = null;
let refreshInflight: Promise<boolean> | null = null;
let onAuthLost: (() => void) | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function bindAuthLost(handler: (() => void) | null) {
  onAuthLost = handler;
}

const SESSION_HINT_KEY = "omaishort.had_session";
const REFRESH_STORE_KEY = "omaishort.rt";
const API_URL_OVERRIDE_KEY = "omaishort.api_url";

function resolveApiBaseUrl(): string {
  const fromEnv = (import.meta.env.VITE_API_BASE_URL ?? "").trim();
  if (fromEnv) return fromEnv.replace(/\/+$/, "");
  if (typeof window !== "undefined") {
    const winVal = (window as Window & { __OMAISHORT_API_URL__?: string }).__OMAISHORT_API_URL__;
    if (typeof winVal === "string" && winVal.trim()) return winVal.trim().replace(/\/+$/, "");
    try {
      const saved = localStorage.getItem(API_URL_OVERRIDE_KEY)?.trim();
      if (saved) return saved.replace(/\/+$/, "");
    } catch {
      /* ignore */
    }
  }
  return "";
}

export const API_BASE_URL = resolveApiBaseUrl();

export function apiUrl(path: string): string {
  if (!path) return API_BASE_URL || "/";
  if (/^https?:\/\//i.test(path)) return path;
  const clean = path.startsWith("/") ? path : `/${path}`;
  return API_BASE_URL ? `${API_BASE_URL}${clean}` : clean;
}

export function mediaUrl(path: string): string {
  const base = apiUrl(path);
  if (!API_BASE_URL || !accessToken) return base;
  const sep = base.includes("?") ? "&" : "?";
  return `${base}${sep}token=${encodeURIComponent(accessToken)}`;
}

function storeCrossOriginRefresh(token: string | null) {
  if (!API_BASE_URL) return;
  try {
    if (token) sessionStorage.setItem(REFRESH_STORE_KEY, token);
    else sessionStorage.removeItem(REFRESH_STORE_KEY);
  } catch {
    /* ignore */
  }
}

function readCrossOriginRefresh(): string | null {
  if (!API_BASE_URL) return null;
  try {
    return sessionStorage.getItem(REFRESH_STORE_KEY);
  } catch {
    return null;
  }
}

function markSessionHint(active: boolean) {
  try {
    if (active) localStorage.setItem(SESSION_HINT_KEY, "1");
    else localStorage.removeItem(SESSION_HINT_KEY);
  } catch {
    /* ignore */
  }
}

export function hasSessionHint(): boolean {
  try {
    return localStorage.getItem(SESSION_HINT_KEY) === "1" || Boolean(readCrossOriginRefresh());
  } catch {
    return false;
  }
}

async function refreshSession(): Promise<boolean> {
  if (!refreshInflight) {
    refreshInflight = (async () => {
      const storedRefresh = readCrossOriginRefresh();
      const init: RequestInit = storedRefresh
        ? {
            method: "POST",
            credentials: "include",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh_token: storedRefresh }),
          }
        : { method: "POST", credentials: "include" };
      const refreshed = await fetch(apiUrl("/auth/refresh"), init);
      if (!refreshed.ok) {
        setAccessToken(null);
        storeCrossOriginRefresh(null);
        markSessionHint(false);
        onAuthLost?.();
        return false;
      }
      const payload = (await refreshed.json()) as AuthPayload;
      setAccessToken(payload.access_token);
      storeCrossOriginRefresh(payload.refresh_token);
      markSessionHint(true);
      return true;
    })().finally(() => {
      refreshInflight = null;
    });
  }
  return refreshInflight;
}

function headers(extra?: HeadersInit, json = false): Headers {
  const out = new Headers(extra);
  if (json && !out.has("Content-Type")) out.set("Content-Type", "application/json");
  if (accessToken && !out.has("Authorization")) out.set("Authorization", `Bearer ${accessToken}`);
  return out;
}

async function parseError(res: Response, fallback: string): Promise<Error> {
  try {
    const data = (await res.json()) as { detail?: unknown; billing?: BillingSnapshot | null };
    const detail = typeof data.detail === "string" ? data.detail : fallback;
    if (res.status === 402) {
      return new ApiError(detail, 402, data.billing ?? null);
    }
    if (typeof data.detail === "string") return new ApiError(data.detail, res.status, data.billing ?? null);
  } catch {
    /* ignore */
  }
  return new ApiError(fallback, res.status);
}

// These endpoints must never trigger a refresh retry (they mint/rotate the session themselves).
const NO_REFRESH = ["/auth/refresh", "/auth/login", "/auth/register", "/auth/logout"];

async function request(path: string, init: RequestInit = {}, retry = true): Promise<Response> {
  const res = await fetch(apiUrl(path), { credentials: "include", ...init, headers: headers(init.headers) });
  if (res.status !== 401 || !retry || NO_REFRESH.some((p) => path.startsWith(p))) return res;
  const ok = await refreshSession();
  if (!ok) return res;
  return request(path, init, false);
}

export function dataFileUrl(abs: string | undefined): string | null {
  if (!abs) return null;
  const norm = abs.replace(/\\/g, "/").trim();
  if (!norm) return null;
  if (norm.startsWith("/files/")) return mediaUrl(norm);
  const match = norm.match(/(?:^|\/)((?:jobs|attachments|templates)\/.+)$/i);
  if (match) return mediaUrl(`/files/${match[1]}`);
  const idx = norm.toLowerCase().lastIndexOf("/data/");
  if (idx === -1) return null;
  return mediaUrl(`/files/${norm.slice(idx + "/data/".length)}`);
}

export async function register(
  email: string,
  password: string,
  displayName?: string,
  inviteCode?: string | null,
): Promise<AuthUser> {
  const res = await request(
    "/auth/register",
    {
      method: "POST",
      headers: headers(undefined, true),
      body: JSON.stringify({
        email,
        password,
        display_name: displayName || null,
        invite_code: inviteCode || null,
      }),
    },
    false,
  );
  if (!res.ok) throw await parseError(res, "Could not register");
  const payload = (await res.json()) as AuthPayload;
  setAccessToken(payload.access_token);
  storeCrossOriginRefresh(payload.refresh_token);
  markSessionHint(true);
  return payload.user;
}

export async function login(email: string, password: string): Promise<AuthUser> {
  const res = await request(
    "/auth/login",
    {
      method: "POST",
      headers: headers(undefined, true),
      body: JSON.stringify({ email, password }),
    },
    false,
  );
  if (!res.ok) throw await parseError(res, "Could not sign in");
  const payload = (await res.json()) as AuthPayload;
  setAccessToken(payload.access_token);
  storeCrossOriginRefresh(payload.refresh_token);
  markSessionHint(true);
  return payload.user;
}

export async function logout(): Promise<void> {
  const storedRefresh = readCrossOriginRefresh();
  await request(
    "/auth/logout",
    storedRefresh
      ? {
          method: "POST",
          headers: headers(undefined, true),
          body: JSON.stringify({ refresh_token: storedRefresh }),
        }
      : { method: "POST" },
    false,
  );
  setAccessToken(null);
  storeCrossOriginRefresh(null);
  markSessionHint(false);
}

export async function readMe(): Promise<AuthUser | null> {
  // Only trigger refresh retry when a prior session existed, avoiding 401 console spam for fresh visitors.
  const res = await request("/auth/me", {}, hasSessionHint());
  if (res.status >= 500) throw new Error(`API unavailable (${res.status})`);
  if (!res.ok) return null;
  markSessionHint(true);
  return (await res.json()) as AuthUser;
}

export async function putSiteTheme(theme: string): Promise<void> {
  const res = await request("/site/theme", {
    method: "PUT",
    headers: headers(undefined, true),
    body: JSON.stringify({ theme }),
  });
  if (!res.ok) throw await parseError(res, `Không lưu được giao diện (${res.status})`);
}

export async function createJob(draft: StoryDraft): Promise<{ id: string }> {
  const res = await request("/jobs", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(draft),
  });
  if (!res.ok) throw await parseError(res, "Could not create job");
  return (await res.json()) as { id: string };
}

export async function listJobs(): Promise<Job[]> {
  const res = await request("/jobs");
  if (!res.ok) throw await parseError(res, "Không tải được danh sách job");
  const data = (await res.json()) as { jobs?: Job[] };
  return Array.isArray(data.jobs) ? data.jobs : [];
}

export async function readJob(id: string): Promise<Job> {
  const res = await request(`/jobs/${id}`);
  if (!res.ok) throw new Error("job not found");
  return (await res.json()) as Job;
}

export async function readVoices(language?: string): Promise<VoiceOption[]> {
  const q = language ? `?language=${encodeURIComponent(language)}` : "";
  const res = await fetch(apiUrl(`/voices${q}`), { credentials: "include" });
  if (!res.ok) return [];
  const data = (await res.json()) as { voices?: VoiceOption[] };
  return Array.isArray(data.voices) ? data.voices : [];
}

export async function uploadAttachment(kind: string, file: File): Promise<AttachmentRow> {
  const body = new FormData();
  body.append("file", file);
  const res = await request(`/attachments?kind=${encodeURIComponent(kind)}`, { method: "POST", body });
  if (!res.ok) throw await parseError(res, "Upload failed");
  return (await res.json()) as AttachmentRow;
}

export async function listAttachments(): Promise<AttachmentRow[]> {
  const res = await request("/attachments");
  if (!res.ok) return [];
  const data = (await res.json()) as { attachments?: AttachmentRow[] };
  return Array.isArray(data.attachments) ? data.attachments : [];
}

export type ScriptTrace = {
  job_id?: string;
  provider?: string;
  title?: string;
  note?: string;
};

export type ProviderStatus = {
  grok_image?: boolean;
  grok_video?: boolean;
  grok_hub?: boolean;
  grok_hub_authed?: boolean;
  grok_opening?: boolean;
  muse_hub?: boolean;
  muse_hub_authed?: boolean;
  muse_hub_challenge?: boolean;
  muse_hub_checkpoint?: string;
  muse_opening?: boolean;
  drama_motion?: string;
  image?: Record<string, boolean>;
  video?: Record<string, boolean>;
  tts?: Record<string, boolean>;
  chatgpt_web?: boolean;
  chatgpt_web_authed?: boolean;
  chatgpt_web_chat?: string;
  chatgpt_opening?: boolean;
  last_script?: ScriptTrace;
};

export type ChatgptCheckResult = {
  ok: boolean;
  authed: boolean;
  composer_ready?: boolean;
  email?: string;
  name?: string;
  chat_url?: string;
  message: string;
  last_script?: ScriptTrace;
};

export async function startChatgptLogin(): Promise<{ status: string }> {
  const res = await request("/providers/chatgpt-login", { method: "POST" });
  if (!res.ok) throw await parseError(res, "Could not open ChatGPT");
  return (await res.json()) as { status: string };
}

export async function checkChatgptSession(): Promise<ChatgptCheckResult> {
  const res = await request("/providers/chatgpt-check", { method: "POST" });
  if (!res.ok) throw await parseError(res, "Không kiểm tra được phiên ChatGPT");
  return (await res.json()) as ChatgptCheckResult;
}

export async function startGrokLogin(): Promise<{ status: string }> {
  const res = await request("/providers/grok-login", { method: "POST" });
  if (!res.ok) throw await parseError(res, "Could not open Grok");
  return (await res.json()) as { status: string };
}

export async function startMuseLogin(): Promise<{ status: string }> {
  const res = await request("/providers/muse-login", { method: "POST" });
  if (!res.ok) throw await parseError(res, "Could not open Muse");
  return (await res.json()) as { status: string };
}

export async function openChatgptContent(): Promise<{ status: string }> {
  const res = await request("/providers/chatgpt-open", { method: "POST" });
  if (!res.ok) throw await parseError(res, "Could not open ChatGPT");
  return (await res.json()) as { status: string };
}

export type ElevenLabsVoice = { id: string; name: string };

export type ElevenLabsHub = {
  enabled: boolean;
  configured: boolean;
  mode?: "anonymous" | "api";
  model_id?: string;
  voice_id: string;
  voice_name: string;
  key_hint: string;
  voices: ElevenLabsVoice[];
  error?: string;
};

export async function readElevenLabs(): Promise<ElevenLabsHub> {
  const res = await request("/providers/elevenlabs");
  if (!res.ok) throw await parseError(res, "Could not read ElevenLabs");
  return (await res.json()) as ElevenLabsHub;
}

export async function saveElevenLabs(body: {
  api_key?: string;
  voice_id?: string;
  enabled?: boolean;
  mode?: "anonymous" | "api";
  model_id?: string;
}): Promise<ElevenLabsHub> {
  const res = await request("/providers/elevenlabs", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Could not save ElevenLabs");
  return (await res.json()) as ElevenLabsHub;
}

export async function readProviders(): Promise<ProviderStatus | null> {
  const res = await request("/providers");
  if (!res.ok) return null;
  return (await res.json()) as ProviderStatus;
}

export type StorageSummary = {
  data_dir: string;
  jobs_bytes: number;
  jobs_files: number;
  job_dirs_count: number;
  mp4_count: number;
  mp4_bytes: number;
  attachments_local_bytes: number;
  attachments_local_files: number;
  total_local_bytes: number;
  orphan_job_ids: string[];
};

export type LocalVideoEntry = {
  id: string;
  title: string;
  kind: string;
  status: string;
  stage: string;
  progress?: string;
  user_id?: string | null;
  user_email?: string | null;
  created_at?: string;
  updated_at?: string;
  download_url?: string | null;
  watch_url: string;
  storage: JobStorageInfo;
};

export type AdminStats = {
  users_total: number;
  operators_total: number;
  jobs_total: number;
  jobs_by_status: Record<string, number>;
  attachments_total: number;
  attachments_bytes: number;
  db_backend: string;
};

export type AdminSettings = {
  site_theme: string;
  themes: string[];
  signup_enabled: boolean;
};

export type AdminOverview = {
  stats: AdminStats;
  storage: StorageSummary;
  settings: AdminSettings;
  providers: ProviderStatus;
};

export type AdminUserRow = {
  id: string;
  email: string;
  display_name: string | null;
  role: "operator" | "creator" | string;
  locked: boolean;
  locked_until: string | null;
  failed_logins: number;
  jobs_count: number;
  attachments_count: number;
  attachments_bytes: number;
  billing?: BillingSnapshot | null;
  plan_code?: string | null;
  credits_remaining?: number | null;
  created_at?: string;
  updated_at?: string;
};

export type InviteInfo = {
  code?: string | null;
  url?: string | null;
  inviter_credits: number;
  invitee_credits: number;
  referred_count: number;
};

export type BillingMe = {
  billing: BillingSnapshot | null;
  ledger: CreditLedgerRow[];
  pending_order: PaymentOrder | null;
  orders?: PaymentOrder[];
  transfer_note: string;
  bank?: BankInfo;
  invite?: InviteInfo;
};

export type AdminBillingOverview = {
  stats: {
    trials_active: number;
    subscriptions_active: number;
    orders_pending: number;
    credits_used_today: number;
    paid_revenue_vnd?: number;
    paid_orders?: number;
    revenue_today_vnd?: number;
    revenue_month_vnd?: number;
    revenue_range_vnd?: number;
    top_plans?: { plan_code: string; orders: number; revenue_vnd: number }[];
  };
  bank?: BankInfo;
  plans: BillingPlan[];
  transfer_note: string;
};

export async function compactJobStorage(jobId: string): Promise<JobStorageInfo> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/compact`, { method: "POST" });
  if (!res.ok) throw await parseError(res, "Không dọn được file tạm của job");
  return (await res.json()) as JobStorageInfo;
}

export async function deleteJob(jobId: string, keepDb = false): Promise<{ freed_bytes: number }> {
  const q = keepDb ? "?keep_db=true" : "";
  const res = await request(`/jobs/${encodeURIComponent(jobId)}${q}`, { method: "DELETE" });
  if (!res.ok) throw await parseError(res, "Không xóa được job");
  return (await res.json()) as { freed_bytes: number };
}

export async function listLocalVideos(allUsers = false): Promise<{ videos: LocalVideoEntry[]; summary: StorageSummary | null }> {
  const q = allUsers ? "?all_users=true" : "";
  const res = await request(`/storage/videos${q}`);
  if (!res.ok) throw await parseError(res, "Không tải được danh sách video local");
  return (await res.json()) as { videos: LocalVideoEntry[]; summary: StorageSummary | null };
}

export async function readAdminOverview(): Promise<AdminOverview> {
  const res = await request("/admin/overview");
  if (!res.ok) throw await parseError(res, "Không tải được tổng quan admin");
  return (await res.json()) as AdminOverview;
}

export async function listAdminUsers(): Promise<AdminUserRow[]> {
  const res = await request("/admin/users");
  if (!res.ok) throw await parseError(res, "Không tải được danh sách người dùng");
  const data = (await res.json()) as { users?: AdminUserRow[] };
  return Array.isArray(data.users) ? data.users : [];
}

export async function patchAdminUser(
  userId: string,
  body: { role?: string; locked?: boolean; display_name?: string; revoke_sessions?: boolean },
): Promise<AdminUserRow> {
  const res = await request(`/admin/users/${encodeURIComponent(userId)}`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không cập nhật được người dùng");
  const data = (await res.json()) as { user: AdminUserRow };
  return data.user;
}

export async function listAdminJobs(statusFilter?: string): Promise<Job[]> {
  const q = statusFilter && statusFilter !== "all" ? `?status=${encodeURIComponent(statusFilter)}` : "";
  const res = await request(`/admin/jobs${q}`);
  if (!res.ok) throw await parseError(res, "Không tải được danh sách job toàn hệ thống");
  const data = (await res.json()) as { jobs?: Job[] };
  return Array.isArray(data.jobs) ? data.jobs : [];
}

export async function retryAdminJob(jobId: string): Promise<{ id: string; status: string }> {
  const res = await request(`/admin/jobs/${encodeURIComponent(jobId)}/retry`, { method: "POST" });
  if (!res.ok) throw await parseError(res, "Không chạy lại được job");
  return (await res.json()) as { id: string; status: string };
}

export async function deleteAdminJob(jobId: string, keepDb = false): Promise<{ freed_bytes: number }> {
  const q = keepDb ? "?keep_db=true" : "";
  const res = await request(`/admin/jobs/${encodeURIComponent(jobId)}${q}`, { method: "DELETE" });
  if (!res.ok) throw await parseError(res, "Không xóa được job");
  return (await res.json()) as { freed_bytes: number };
}

export async function readAdminStorage(): Promise<{ summary: StorageSummary; videos: LocalVideoEntry[] }> {
  const res = await request("/admin/storage");
  if (!res.ok) throw await parseError(res, "Không đọc được thông tin lưu trữ local");
  return (await res.json()) as { summary: StorageSummary; videos: LocalVideoEntry[] };
}

export async function cleanupAdminStorage(body: {
  remove_orphans?: boolean;
  compact_done?: boolean;
}): Promise<{ freed_bytes: number; removed_orphans: string[]; compacted_jobs: string[]; summary: StorageSummary }> {
  const res = await request("/admin/storage/cleanup", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không dọn dẹp được ổ đĩa local");
  return (await res.json()) as {
    freed_bytes: number;
    removed_orphans: string[];
    compacted_jobs: string[];
    summary: StorageSummary;
  };
}

export async function saveAdminSettings(body: {
  site_theme?: string;
  signup_enabled?: boolean;
}): Promise<AdminSettings> {
  const res = await request("/admin/settings", {
    method: "PUT",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không lưu được cài đặt hệ thống");
  return (await res.json()) as AdminSettings;
}

export async function listBillingPlans(): Promise<{ plans: BillingPlan[]; transfer_note: string; bank?: BankInfo }> {
  const res = await request("/billing/plans");
  if (!res.ok) throw await parseError(res, "Không tải được bảng giá");
  return (await res.json()) as { plans: BillingPlan[]; transfer_note: string; bank?: BankInfo };
}

export async function readBillingMe(): Promise<BillingMe> {
  const res = await request("/billing/me");
  if (!res.ok) throw await parseError(res, "Không đọc được gói của bạn");
  return (await res.json()) as BillingMe;
}

export async function checkoutPlan(
  planCode: string,
): Promise<{ order: PaymentOrder; transfer_note: string; bank?: BankInfo }> {
  const res = await request("/billing/checkout", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ plan_code: planCode }),
  });
  if (!res.ok) throw await parseError(res, "Không tạo được đơn đăng ký gói");
  return (await res.json()) as { order: PaymentOrder; transfer_note: string; bank?: BankInfo };
}

export async function cancelBillingOrder(orderId: string): Promise<{ order: PaymentOrder }> {
  const res = await request(`/billing/orders/${encodeURIComponent(orderId)}/cancel`, { method: "POST" });
  if (!res.ok) throw await parseError(res, "Không hủy được đơn");
  return (await res.json()) as { order: PaymentOrder };
}

export async function readAdminBillingOverview(): Promise<AdminBillingOverview> {
  const res = await request("/admin/billing/overview");
  if (!res.ok) throw await parseError(res, "Không tải được tổng quan billing");
  return (await res.json()) as AdminBillingOverview;
}

export async function listAdminBillingOrders(params?: {
  status?: string;
  plan_code?: string;
  limit?: number;
  offset?: number;
}): Promise<{ orders: PaymentOrder[]; total: number }> {
  const q = new URLSearchParams();
  if (params?.status) q.set("status", params.status);
  if (params?.plan_code) q.set("plan_code", params.plan_code);
  if (params?.limit) q.set("limit", String(params.limit));
  if (params?.offset) q.set("offset", String(params.offset));
  const suffix = q.toString() ? `?${q}` : "";
  const res = await request(`/admin/billing/orders${suffix}`);
  if (!res.ok) throw await parseError(res, "Không tải được đơn thanh toán");
  const data = (await res.json()) as { orders?: PaymentOrder[]; total?: number };
  return { orders: Array.isArray(data.orders) ? data.orders : [], total: data.total ?? 0 };
}

export async function patchAdminBillingOrder(
  orderId: string,
  body: { status: "paid" | "rejected" | "canceled" | "expired"; admin_note?: string },
): Promise<{ order: PaymentOrder; billing: BillingSnapshot | null }> {
  const res = await request(`/admin/billing/orders/${encodeURIComponent(orderId)}`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không cập nhật được đơn");
  return (await res.json()) as { order: PaymentOrder; billing: BillingSnapshot | null };
}

export async function grantAdminCredits(
  userId: string,
  body: { credits: number; note?: string; extend_days?: number },
): Promise<{ subscription: Record<string, unknown>; billing: BillingSnapshot | null }> {
  const res = await request(`/admin/billing/users/${encodeURIComponent(userId)}/grant`, {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không cấp credit được");
  return (await res.json()) as { subscription: Record<string, unknown>; billing: BillingSnapshot | null };
}

export async function patchAdminBillingPlan(
  code: string,
  body: { credits?: number; price_vnd?: number; active?: boolean; period_days?: number; name?: string },
): Promise<BillingPlan> {
  const res = await request(`/admin/billing/plans/${encodeURIComponent(code)}`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không sửa được gói");
  const data = (await res.json()) as { plan: BillingPlan };
  return data.plan;
}

export async function createAdminBillingPlan(body: {
  code: string;
  name: string;
  credits: number;
  period_days: number;
  price_vnd: number;
  active?: boolean;
}): Promise<BillingPlan> {
  const res = await request("/admin/billing/plans", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không tạo được gói");
  const data = (await res.json()) as { plan: BillingPlan };
  return data.plan;
}

export async function saveAdminBillingSettings(body: {
  transfer_note?: string;
  bank_name?: string;
  bank_account?: string;
  bank_holder?: string;
  bank_bin?: string;
  paypal_email?: string;
  usdt_bep20?: string;
}): Promise<{ bank: BankInfo; transfer_note: string }> {
  const res = await request("/admin/billing/settings", {
    method: "PUT",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không lưu được thông tin chuyển khoản");
  return (await res.json()) as { bank: BankInfo; transfer_note: string };
}

export async function forgotPassword(email: string): Promise<void> {
  const res = await request("/auth/forgot-password", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ email }),
  });
  if (!res.ok) throw await parseError(res, "Không gửi được yêu cầu đặt lại mật khẩu");
}

export async function resetPassword(token: string, password: string): Promise<AuthUser> {
  const res = await request("/auth/reset-password", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ token, password }),
  });
  if (!res.ok) throw await parseError(res, "Không đặt lại được mật khẩu");
  const data = (await res.json()) as AuthPayload;
  setAccessToken(data.access_token);
  return data.user;
}

export async function googleAuthStatus(): Promise<{ enabled: boolean }> {
  const res = await request("/auth/google/status");
  if (!res.ok) return { enabled: false };
  return (await res.json()) as { enabled: boolean };
}

export async function startGoogleLogin(inviteCode?: string | null): Promise<{ authorize_url: string }> {
  const q = inviteCode ? `?invite=${encodeURIComponent(inviteCode)}` : "";
  const res = await request(`/auth/google/start${q}`);
  if (!res.ok) throw await parseError(res, "Google login chưa cấu hình");
  return (await res.json()) as { authorize_url: string };
}

export async function linkGoogleAccount(): Promise<{ linked: boolean; user?: AuthUser }> {
  const res = await request("/auth/google/link-account", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ confirm: true }),
  });
  if (!res.ok) throw await parseError(res, "Không liên kết được Google");
  return (await res.json()) as { linked: boolean; user?: AuthUser };
}

export type TicketCapabilities = {
  can_edit: boolean;
  can_delete: boolean;
  can_reply: boolean;
  can_confirm: boolean;
  can_reopen: boolean;
};

export type SupportTicket = {
  id: string;
  user_id: string;
  category: string;
  subject: string;
  status: string;
  priority?: string;
  created_at: string;
  updated_at: string;
  closed_at?: string | null;
  user_email?: string | null;
  capabilities?: TicketCapabilities;
};

export type SupportMessage = {
  id: string;
  ticket_id: string;
  author_id: string;
  author_role: string;
  body: string;
  created_at: string;
  image_url?: string | null;
};

export async function readSupportContact(): Promise<{ support_email?: string | null; support_zalo_url?: string | null }> {
  const res = await request("/support/contact");
  if (!res.ok) throw await parseError(res, "Không đọc được thông tin hỗ trợ");
  return (await res.json()) as { support_email?: string | null; support_zalo_url?: string | null };
}

export async function createSupportTicket(body: {
  category: string;
  subject: string;
  body: string;
  priority?: string;
}): Promise<{ ticket: SupportTicket; messages: SupportMessage[] }> {
  const res = await request("/support/tickets", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không tạo được ticket");
  return (await res.json()) as { ticket: SupportTicket; messages: SupportMessage[] };
}

export async function listSupportTickets(): Promise<SupportTicket[]> {
  const res = await request("/support/tickets");
  if (!res.ok) throw await parseError(res, "Không tải được ticket");
  const data = (await res.json()) as { tickets?: SupportTicket[] };
  return Array.isArray(data.tickets) ? data.tickets : [];
}

export async function readSupportTicket(
  id: string,
): Promise<{ ticket: SupportTicket; messages: SupportMessage[] }> {
  const res = await request(`/support/tickets/${encodeURIComponent(id)}`);
  if (!res.ok) throw await parseError(res, "Không đọc được ticket");
  return (await res.json()) as { ticket: SupportTicket; messages: SupportMessage[] };
}

export async function replySupportTicket(id: string, body: string, imageDataUrl?: string | null): Promise<void> {
  const res = await request(`/support/tickets/${encodeURIComponent(id)}/messages`, {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ body, image_data_url: imageDataUrl || null }),
  });
  if (!res.ok) throw await parseError(res, "Không gửi được phản hồi");
}

export async function patchSupportTicket(
  id: string,
  body: {
    category?: string;
    subject?: string;
    body?: string;
    priority?: string;
    action?: "confirm" | "reopen";
  },
): Promise<{ ticket: SupportTicket; messages: SupportMessage[] }> {
  const res = await request(`/support/tickets/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không cập nhật được ticket");
  return (await res.json()) as { ticket: SupportTicket; messages: SupportMessage[] };
}

export async function deleteSupportTicket(id: string): Promise<void> {
  const path = `/support/tickets/${encodeURIComponent(id)}`;
  const res = await request(path, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify({ action: "delete" }),
  });
  if (!res.ok) throw await parseError(res, "Không xóa được ticket");
}

export async function listAdminSupportTickets(statusFilter?: string): Promise<SupportTicket[]> {
  const q = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : "";
  const res = await request(`/admin/support/tickets${q}`);
  if (!res.ok) throw await parseError(res, "Không tải được ticket admin");
  const data = (await res.json()) as { tickets?: SupportTicket[] };
  return Array.isArray(data.tickets) ? data.tickets : [];
}

export async function patchAdminSupportTicket(id: string, statusValue: string): Promise<SupportTicket> {
  const res = await request(`/admin/support/tickets/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify({ status: statusValue }),
  });
  if (!res.ok) throw await parseError(res, "Không cập nhật ticket");
  const data = (await res.json()) as { ticket: SupportTicket };
  return data.ticket;
}

export type DraftScriptResponse = {
  title: string;
  kind: string;
  provider: string;
  note?: string;
  text: string;
  structure: StoryStructureData;
  bible: CharacterBibleData;
};

export async function draftScript(body: {
  kind: string;
  text: string;
  language: string;
  target_seconds: number;
  source_url?: string | null;
  script_brief?: string | null;
}): Promise<DraftScriptResponse> {
  const res = await request("/scripts/draft", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không soạn được dàn ý nội dung");
  return (await res.json()) as DraftScriptResponse;
}

export async function rewriteScript(body: {
  kind: string;
  title?: string;
  language: string;
  target_seconds: number;
  beat: string;
  instruction?: string;
  structure: StoryStructureData;
}): Promise<{ structure: StoryStructureData; provider: string; text: string }> {
  const res = await request("/scripts/rewrite", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không viết lại được nội dung");
  return (await res.json()) as { structure: StoryStructureData; provider: string; text: string };
}

export async function patchJobMeta(
  jobId: string,
  body: {
    title?: string;
    voice_id?: string;
    language?: string;
    target_seconds?: number;
    script_brief?: string;
    bgm_enabled?: boolean;
    bgm_volume?: number;
    logo_enabled?: boolean;
  },
): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không lưu được cài đặt dự án");
  return (await res.json()) as Job;
}

export async function patchJobStructure(
  jobId: string,
  body: Partial<StoryStructureData> & { sync_scenes?: boolean },
): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/structure`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không lưu được cấu trúc nội dung");
  return (await res.json()) as Job;
}

export async function aiRewriteJobStructure(
  jobId: string,
  body: { beat?: string; instruction?: string; sync_scenes?: boolean },
): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/ai-rewrite`, {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không viết lại được bằng AI");
  return (await res.json()) as Job;
}

export async function patchJobBible(jobId: string, bible: CharacterBibleData): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/bible`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify(bible),
  });
  if (!res.ok) throw await parseError(res, "Không lưu được hồ sơ nhân vật / bối cảnh");
  return (await res.json()) as Job;
}

export async function patchJobScene(
  jobId: string,
  sceneIndex: number,
  body: {
    dialogue_or_vo?: string;
    action?: string;
    image_prompt?: string;
    location?: string;
    emotion?: string;
    mood?: string;
    lighting?: string;
    duration_sec?: number;
    camera?: string;
    motion?: string;
  },
): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/scenes/${sceneIndex}`, {
    method: "PATCH",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, `Không lưu được cảnh ${sceneIndex}`);
  return (await res.json()) as Job;
}

export async function regenerateSceneStill(
  jobId: string,
  sceneIndex: number,
  prompt?: string,
  source: "auto" | "grok" | "chatgpt" | "search" = "auto",
): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/scenes/${sceneIndex}/regenerate-still`, {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ prompt: prompt || null, source }),
  });
  if (!res.ok) throw await parseError(res, `Không tạo lại được ảnh cảnh ${sceneIndex}`);
  return (await res.json()) as Job;
}

export async function fillJobStills(
  jobId: string,
  source: "auto" | "grok" | "chatgpt" | "search" = "auto",
  forceAll = false,
): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/fill-stills`, {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ source, force_all: forceAll }),
  });
  if (!res.ok) throw await parseError(res, "Không bù được ảnh các cảnh");
  return (await res.json()) as Job;
}

export async function pauseJob(jobId: string): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/pause`, {
    method: "POST",
    headers: headers(undefined, false),
  });
  if (!res.ok) throw await parseError(res, "Không tạm dừng được job");
  return (await res.json()) as Job;
}

export async function resumeJob(jobId: string, regenerateStills = false): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/resume`, {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ regenerate_stills: regenerateStills }),
  });
  if (!res.ok) throw await parseError(res, "Không tiếp tục được job");
  return (await res.json()) as Job;
}

export async function uploadSceneStill(
  jobId: string,
  sceneIndex: number,
  file: File,
): Promise<Job> {
  const form = new FormData();
  form.append("file", file);
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/scenes/${sceneIndex}/upload-still`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw await parseError(res, `Không tải được ảnh lên cảnh ${sceneIndex}`);
  return (await res.json()) as Job;
}

export async function rerenderJob(jobId: string, regenerateStills = false): Promise<Job> {
  const res = await request(`/jobs/${encodeURIComponent(jobId)}/rerender`, {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify({ regenerate_stills: regenerateStills }),
  });
  if (!res.ok) throw await parseError(res, "Không chạy lại được bước render MP4");
  return (await res.json()) as Job;
}

export async function reverseEngineerVideo(
  file: File,
  opts?: { name?: string; language?: string; useVlm?: boolean; transcribe?: boolean },
): Promise<VideoBlueprint> {
  const form = new FormData();
  form.append("file", file);
  const params = new URLSearchParams();
  if (opts?.name) params.set("name", opts.name);
  if (opts?.language) params.set("language", opts.language);
  params.set("use_vlm", String(opts?.useVlm ?? true));
  params.set("transcribe", String(opts?.transcribe ?? false));
  const res = await request(`/templates/reverse?${params.toString()}`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw await parseError(res, "Không dịch ngược được video mẫu");
  return (await res.json()) as VideoBlueprint;
}

export async function listTemplates(): Promise<VideoBlueprint[]> {
  const res = await request("/templates");
  if (!res.ok) return [];
  const data = (await res.json()) as { templates?: VideoBlueprint[] };
  return Array.isArray(data.templates) ? data.templates : [];
}

export async function deleteTemplate(templateId: string): Promise<void> {
  const res = await request(`/templates/${encodeURIComponent(templateId)}`, { method: "DELETE" });
  if (!res.ok) throw await parseError(res, "Không xoá được mẫu video");
}

export async function deleteAttachment(attachmentId: string): Promise<void> {
  const res = await request(`/attachments/${encodeURIComponent(attachmentId)}`, { method: "DELETE" });
  if (!res.ok) throw await parseError(res, "Không xoá được file đính kèm");
}

export async function readScriptPresets(): Promise<{
  viral_presets: Record<string, ViralPreset[]>;
  caption_presets: CaptionPreset[];
}> {
  const res = await fetch(apiUrl("/scripts/presets"), { credentials: "include" });
  if (!res.ok) return { viral_presets: {}, caption_presets: [] };
  return (await res.json()) as {
    viral_presets: Record<string, ViralPreset[]>;
    caption_presets: CaptionPreset[];
  };
}

export async function scoreViralScript(body: {
  kind: string;
  text: string;
  language: string;
  target_seconds: number;
  structure?: StoryStructureData | null;
}): Promise<ViralScoreResult> {
  const res = await request("/scripts/viral-score", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không chấm được điểm viral");
  return (await res.json()) as ViralScoreResult;
}

export async function boostViralScript(body: {
  kind: string;
  title?: string;
  text: string;
  language: string;
  target_seconds: number;
  instruction?: string;
  structure?: StoryStructureData | null;
}): Promise<{
  structure: StoryStructureData;
  text: string;
  provider: string;
  note?: string;
  before: ViralScoreResult;
  after: ViralScoreResult;
}> {
  const res = await request("/scripts/viral-boost", {
    method: "POST",
    headers: headers(undefined, true),
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await parseError(res, "Không tối ưu viral được kịch bản");
  return (await res.json()) as {
    structure: StoryStructureData;
    text: string;
    provider: string;
    note?: string;
    before: ViralScoreResult;
    after: ViralScoreResult;
  };
}
