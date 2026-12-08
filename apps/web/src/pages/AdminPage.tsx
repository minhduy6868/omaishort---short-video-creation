import { useCallback, useEffect, useState } from "react";
import {
  cleanupAdminStorage,
  compactJobStorage,
  deleteAdminJob,
  createAdminBillingPlan,
  grantAdminCredits,
  listAdminBillingOrders,
  listAdminJobs,
  listAdminSupportTickets,
  listAdminUsers,
  mediaUrl,
  openChatgptContent,
  patchAdminBillingOrder,
  patchAdminBillingPlan,
  patchAdminSupportTicket,
  patchAdminUser,
  readAdminBillingOverview,
  readAdminOverview,
  readAdminStorage,
  readProviders,
  readSupportTicket,
  replySupportTicket,
  retryAdminJob,
  saveAdminBillingSettings,
  saveAdminSettings,
  startChatgptLogin,
  startGrokLogin,
  type AdminBillingOverview,
  type AdminOverview,
  type AdminUserRow,
  type LocalVideoEntry,
  type PaymentOrder,
  type ProviderStatus,
  type StorageSummary,
  type SupportMessage,
  type SupportTicket,
} from "../api";
import {
  CounterCard,
  PageHeader,
  ProgressBar,
  StatusPill,
  orderStatusLabel,
  progressCopy,
  progressFromJob,
  stageLabel,
  ticketStatusLabel,
  toneForOrderStatus,
  toneForStatus,
  toneForTicketStatus,
} from "../components";
import { useNav } from "../nav";
import { useSession } from "../session";
import { SiteThemePicker } from "../theme";
import type { Job } from "../types";

type AdminTab = "overview" | "users" | "jobs" | "storage" | "billing" | "support";

const TABS: { id: AdminTab; label: string }[] = [
  { id: "overview", label: "Tổng quan & Cloudflare" },
  { id: "users", label: "Người dùng" },
  { id: "billing", label: "Gói & đơn" },
  { id: "support", label: "Hỗ trợ" },
  { id: "jobs", label: "Toàn bộ Job" },
  { id: "storage", label: "Lưu trữ Video Local" },
];

const JOB_FILTERS: { id: string; label: string }[] = [
  { id: "all", label: "Tất cả" },
  { id: "running", label: "Đang chạy" },
  { id: "paused", label: "Tạm dừng" },
  { id: "done", label: "Đã xong" },
  { id: "failed", label: "Lỗi" },
];

function formatBytes(bytes?: number): string {
  const val = bytes ?? 0;
  if (val < 1024) return `${val} B`;
  if (val < 1024 * 1024) return `${(val / 1024).toFixed(1)} KB`;
  return `${(val / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(value?: string | null): string {
  if (!value) return "Chưa có";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function jobKind(job: Job): string {
  return job.storyboard?.kind || (typeof job.input?.kind === "string" ? job.input.kind : "drama");
}

function jobTitle(job: Job): string {
  return job.storyboard?.title || (typeof job.input?.genre === "string" ? `${jobKind(job)} · ${job.input.genre}` : job.id);
}

export function AdminPage() {
  const { user } = useSession();
  const { go } = useNav();
  const [tab, setTab] = useState<AdminTab>("overview");
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<AdminUserRow[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobFilter, setJobFilter] = useState<string>("all");
  const [storageData, setStorageData] = useState<{ summary: StorageSummary; videos: LocalVideoEntry[] } | null>(null);
  const [providers, setProviders] = useState<ProviderStatus | null>(null);
  const [billingOverview, setBillingOverview] = useState<AdminBillingOverview | null>(null);
  const [billingOrders, setBillingOrders] = useState<PaymentOrder[]>([]);
  const [orderFilter, setOrderFilter] = useState("all");
  const [orderTotal, setOrderTotal] = useState(0);
  const [grantUserId, setGrantUserId] = useState("");
  const [grantCredits, setGrantCredits] = useState(3);
  const [editingPlanCode, setEditingPlanCode] = useState<string | null>(null);
  const [planForm, setPlanForm] = useState<{ credits: number; period_days: number; price_vnd: number }>({
    credits: 20,
    period_days: 30,
    price_vnd: 199000,
  });
  const [bankForm, setBankForm] = useState({
    bank_name: "",
    bank_account: "",
    bank_holder: "",
    bank_bin: "",
    paypal_email: "",
    usdt_bep20: "",
    transfer_note: "",
  });
  const [newPlan, setNewPlan] = useState({
    code: "",
    name: "",
    credits: 30,
    period_days: 30,
    price_vnd: 299000,
  });
  const [supportTickets, setSupportTickets] = useState<SupportTicket[]>([]);
  const [supportDetail, setSupportDetail] = useState<{ ticket: SupportTicket; messages: SupportMessage[] } | null>(
    null,
  );
  const [supportReply, setSupportReply] = useState("");
  const [chatgptOpening, setChatgptOpening] = useState(false);
  const [grokOpening, setGrokOpening] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const isOperator = user?.role === "operator";

  const refreshAll = useCallback(async () => {
    if (!isOperator) return;
    setError(null);
    try {
      const [ov, usr, jb, st, prov, bill, orders, tickets] = await Promise.all([
        readAdminOverview(),
        listAdminUsers(),
        listAdminJobs(),
        readAdminStorage(),
        readProviders(),
        readAdminBillingOverview(),
        listAdminBillingOrders({
          status: orderFilter === "all" ? undefined : orderFilter,
          limit: 50,
        }),
        listAdminSupportTickets(),
      ]);
      setOverview(ov);
      setUsers(usr);
      setJobs(jb);
      setStorageData(st);
      setProviders(prov);
      setBillingOverview(bill);
      setBillingOrders(orders.orders);
      setOrderTotal(orders.total);
      setSupportTickets(tickets);
      setBankForm({
        bank_name: bill.bank?.bank_name || "",
        bank_account: bill.bank?.bank_account || "",
        bank_holder: bill.bank?.bank_holder || "",
        bank_bin: bill.bank?.bank_bin || "",
        paypal_email: bill.bank?.paypal_email || "",
        usdt_bep20: bill.bank?.usdt_bep20 || "",
        transfer_note: bill.transfer_note || "",
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không tải được dữ liệu quản trị");
    }
  }, [isOperator, orderFilter]);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  useEffect(() => {
    if (!chatgptOpening && !grokOpening) return;
    const timer = window.setInterval(() => {
      void readProviders().then((status) => {
        setProviders(status);
        if (chatgptOpening && !status?.chatgpt_opening) {
          setChatgptOpening(false);
          setMessage(
            status?.chatgpt_web_authed
              ? "Đã lưu phiên ChatGPT."
              : "Đã đóng cửa sổ ChatGPT. Bấm Đăng nhập ChatGPT nếu chưa hoàn tất.",
          );
        }
        if (grokOpening && !status?.grok_opening) {
          setGrokOpening(false);
          setMessage(
            status?.grok_hub_authed
              ? "Đã lưu phiên Grok."
              : "Đã đóng cửa sổ Grok. Bấm Đăng nhập Grok nếu chưa hoàn tất.",
          );
        }
      });
    }, 2000);
    return () => window.clearInterval(timer);
  }, [chatgptOpening, grokOpening]);

  if (!isOperator) {
    return (
      <section className="page-stack">
        <PageHeader
          kicker="Admin Console"
          title="Khu vực Quản trị"
          lede="Chỉ tài khoản Admin (operator) mới có quyền truy cập trang quản trị hệ thống."
        />
        <section className="panel">
          <p className="err">Tài khoản hiện tại ({user?.email}) có quyền creator, không có quyền truy cập Admin Console.</p>
          <div className="hub-actions" style={{ marginTop: "12px" }}>
            <button type="button" onClick={() => go("/work")}>
              Quay về Việc của tôi
            </button>
          </div>
        </section>
      </section>
    );
  }

  const stats = overview?.stats;
  const storageSummary = storageData?.summary ?? overview?.storage;
  const filteredJobs = jobs.filter((job) => {
    if (jobFilter === "all") return true;
    if (jobFilter === "running") return job.status === "running" || job.status === "queued";
    return job.status === jobFilter;
  });

  return (
    <section className="page-stack admin-page">
      <PageHeader
        kicker="System Administration"
        title="Quản trị Hệ thống"
        lede="Quản lý tài khoản trên Cloudflare D1, giám sát hàng đợi toàn hệ thống và quản lý kho lưu trữ video MP4 local."
        actions={
          <button type="button" className="ghost" disabled={busy} onClick={() => void refreshAll()}>
            Làm mới dữ liệu
          </button>
        }
      />

      <div className="counter-grid">
        <CounterCard
          label="Người dùng (D1)"
          value={stats?.users_total ?? 0}
          hint={`${stats?.operators_total ?? 1} operator · Cloudflare ${stats?.db_backend ?? "d1"}`}
        />
        <CounterCard
          label="Tổng số Job"
          value={stats?.jobs_total ?? 0}
          hint={`${stats?.jobs_by_status?.done ?? 0} xong · ${stats?.jobs_by_status?.failed ?? 0} lỗi`}
        />
        <CounterCard
          label="Video MP4 Local"
          value={storageSummary?.mp4_count ?? 0}
          hint={`${formatBytes(storageSummary?.mp4_bytes)} MP4 trên đĩa`}
        />
        <CounterCard
          label="Thư mục Job Local"
          value={storageSummary?.job_dirs_count ?? 0}
          hint={`${formatBytes(storageSummary?.total_local_bytes)} · ${stats?.attachments_total ?? 0} attachments`}
        />
      </div>

      <section className="panel">
        <div className="section-head">
          <div>
            <p className="kicker">Console</p>
            <h2>Phân hệ quản trị</h2>
          </div>
          <div className="segmented" role="tablist" aria-label="Phân hệ quản trị">
            {TABS.map((item) => (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={tab === item.id}
                className={tab === item.id ? "on" : ""}
                onClick={() => {
                  setTab(item.id);
                  setMessage(null);
                }}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
        {message ? <p className="meta">{message}</p> : null}
        {error ? <p className="err">{error}</p> : null}
      </section>

      {tab === "overview" ? (
        <div className="account-grid">
          <section className="panel">
            <div className="section-head compact">
              <div>
                <p className="kicker">Cloudflare Settings</p>
                <h2>Cấu hình toàn hệ thống</h2>
                <p className="panel-subtitle">Lưu trữ đồng bộ trong bảng settings trên Cloudflare D1.</p>
              </div>
            </div>
            <SiteThemePicker editable />
            <div className="hub-actions" style={{ marginTop: "16px" }}>
              <label className="check">
                <input
                  type="checkbox"
                  checked={overview?.settings?.signup_enabled ?? true}
                  disabled={busy}
                  onChange={(event) => {
                    const next = event.target.checked;
                    setBusy(true);
                    void saveAdminSettings({ signup_enabled: next })
                      .then((saved) => {
                        setOverview((prev) => (prev ? { ...prev, settings: saved } : prev));
                        setMessage(next ? "Đã mở đăng ký tài khoản mới." : "Đã khóa đăng ký tài khoản mới.");
                      })
                      .catch((err) => setError(err instanceof Error ? err.message : "Lỗi cập nhật cài đặt"))
                      .finally(() => setBusy(false));
                  }}
                />
                Cho phép người dùng mới tự đăng ký tài khoản (`/register`)
              </label>
            </div>
          </section>

          <section className="panel">
            <div className="section-head compact">
              <div>
                <p className="kicker">Architecture</p>
                <h2>Cloudflare D1 & Local Storage</h2>
                <p className="panel-subtitle">
                  Database, tài khoản, lịch sử job và attachment lưu trên Cloudflare; file video MP4 lưu tại ổ đĩa máy chủ render.
                </p>
              </div>
            </div>
            <div className="provider-card-grid">
              <article className="provider-tile">
                <StatusPill label="active" tone="done" />
                <strong>DB: {stats?.db_backend || "cloudflare-d1"}</strong>
              </article>
              <article className="provider-tile">
                <StatusPill label={overview?.settings?.signup_enabled ? "open" : "closed"} tone={overview?.settings?.signup_enabled ? "done" : "idle"} />
                <strong>Signup: {overview?.settings?.signup_enabled ? "Mở" : "Đóng"}</strong>
              </article>
              <article className="provider-tile">
                <StatusPill label={`${storageSummary?.mp4_count ?? 0} MP4`} tone="accent" />
                <strong>Local MP4: {formatBytes(storageSummary?.mp4_bytes)}</strong>
              </article>
              <article className="provider-tile">
                <StatusPill label={`${stats?.attachments_total ?? 0} files`} tone="done" />
                <strong>Attachments: {formatBytes(stats?.attachments_bytes)}</strong>
              </article>
            </div>
            <p className="meta" style={{ marginTop: "12px" }}>
              Thư mục lưu trữ video local: <code>{storageSummary?.data_dir || "data/"}</code>
            </p>
            <div className="hub-actions" style={{ marginTop: "16px" }}>
              <button
                type="button"
                className={providers?.chatgpt_web_authed ? "ghost" : undefined}
                disabled={chatgptOpening}
                onClick={() => {
                  setError(null);
                  setChatgptOpening(true);
                  void startChatgptLogin()
                    .then(() => setMessage("Chrome đang mở ChatGPT. Đăng nhập trên cửa sổ đó."))
                    .catch((err) => {
                      setChatgptOpening(false);
                      setError(err instanceof Error ? err.message : "Không mở được ChatGPT");
                    });
                }}
              >
                {chatgptOpening ? "Đang chờ ChatGPT…" : providers?.chatgpt_web_authed ? "ChatGPT: Đăng nhập lại" : "Đăng nhập ChatGPT"}
              </button>
              {providers?.chatgpt_web_authed ? (
                <button
                  type="button"
                  className="ghost"
                  disabled={chatgptOpening}
                  onClick={() => {
                    void openChatgptContent()
                      .then(() => setMessage("Đã mở cửa sổ hội thoại ChatGPT hôm nay."))
                      .catch((err) => setError(err instanceof Error ? err.message : "Không mở được ChatGPT"));
                  }}
                >
                  Mở ChatGPT hôm nay
                </button>
              ) : null}
              <button
                type="button"
                className={providers?.grok_hub_authed ? "ghost" : undefined}
                disabled={grokOpening}
                onClick={() => {
                  setError(null);
                  setGrokOpening(true);
                  void startGrokLogin()
                    .then(() => setMessage("Chrome đang mở grok.com/imagine. Đăng nhập trên cửa sổ đó."))
                    .catch((err) => {
                      setGrokOpening(false);
                      setError(err instanceof Error ? err.message : "Không mở được Grok");
                    });
                }}
              >
                {grokOpening ? "Đang chờ Grok…" : providers?.grok_hub_authed ? "Grok: Đăng nhập lại" : "Đăng nhập Grok"}
              </button>
            </div>
          </section>
        </div>
      ) : null}

      {tab === "users" ? (
        <section className="panel">
          <div className="section-head">
            <div>
              <p className="kicker">Cloudflare D1 Users</p>
              <h2>Quản lý Người dùng ({users.length})</h2>
              <p className="panel-subtitle">Phân quyền operator/creator, mở khóa hoặc khóa tài khoản và thu hồi phiên đăng nhập.</p>
            </div>
          </div>
          <div className="job-table-wrap">
            <table className="job-table">
              <thead>
                <tr>
                  <th>Người dùng</th>
                  <th>Vai trò</th>
                  <th>Gói</th>
                  <th>Trạng thái</th>
                  <th>Số Job</th>
                  <th>Attachments</th>
                  <th>Ngày tạo</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {users.map((row) => {
                  const isSelf = row.id === user?.id;
                  return (
                    <tr key={row.id}>
                      <td>
                        <strong>{row.display_name || row.email}</strong>
                        <div>
                          <span>{row.email}</span>
                        </div>
                      </td>
                      <td>
                        <span className="table-badge">{row.role}</span>
                      </td>
                      <td>
                        {row.plan_code || "—"}
                        {typeof row.credits_remaining === "number" ? ` · ${row.credits_remaining}` : ""}
                      </td>
                      <td>
                        <StatusPill label={row.locked ? "locked" : "active"} tone={row.locked ? "failed" : "done"} />
                      </td>
                      <td>{row.jobs_count}</td>
                      <td>
                        {row.attachments_count} ({formatBytes(row.attachments_bytes)})
                      </td>
                      <td>{formatDate(row.created_at)}</td>
                      <td>
                        <div className="hub-actions">
                          <button
                            type="button"
                            className="ghost"
                            disabled={busy || (isSelf && row.role === "operator" && (stats?.operators_total ?? 1) <= 1)}
                            onClick={() => {
                              const nextRole = row.role === "operator" ? "creator" : "operator";
                              setBusy(true);
                              void patchAdminUser(row.id, { role: nextRole })
                                .then(() => {
                                  setMessage(`Đã đổi quyền ${row.email} sang ${nextRole}.`);
                                  return refreshAll();
                                })
                                .catch((err) => setError(err instanceof Error ? err.message : "Lỗi đổi quyền"))
                                .finally(() => setBusy(false));
                            }}
                          >
                            {row.role === "operator" ? "Hạ xuống Creator" : "Nâng lên Admin"}
                          </button>
                          {!isSelf ? (
                            <>
                              <button
                                type="button"
                                className="ghost"
                                disabled={busy}
                                onClick={() => {
                                  setBusy(true);
                                  void patchAdminUser(row.id, { locked: !row.locked })
                                    .then(() => {
                                      setMessage(row.locked ? `Đã mở khóa ${row.email}.` : `Đã khóa ${row.email}.`);
                                      return refreshAll();
                                    })
                                    .catch((err) => setError(err instanceof Error ? err.message : "Lỗi khóa/mở khóa"))
                                    .finally(() => setBusy(false));
                                }}
                              >
                                {row.locked ? "Mở khóa" : "Khóa"}
                              </button>
                              <button
                                type="button"
                                className="ghost"
                                disabled={busy}
                                onClick={() => {
                                  setBusy(true);
                                  void patchAdminUser(row.id, { revoke_sessions: true })
                                    .then(() => {
                                      setMessage(`Đã thu hồi toàn bộ phiên đăng nhập của ${row.email}.`);
                                      return refreshAll();
                                    })
                                    .catch((err) => setError(err instanceof Error ? err.message : "Lỗi thu hồi phiên"))
                                    .finally(() => setBusy(false));
                                }}
                              >
                                Thu hồi phiên
                              </button>
                            </>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      {tab === "billing" ? (
        <section className="panel">
          <div className="section-head">
            <div>
              <p className="kicker">Billing</p>
              <h2>Gói & đơn chuyển khoản</h2>
              <p className="panel-subtitle">Duyệt đơn pending, cấp credit tay, chỉnh giá gói seed.</p>
            </div>
          </div>
          <div className="hub-grid">
            <CounterCard label="Trial đang chạy" value={billingOverview?.stats.trials_active ?? 0} />
            <CounterCard label="Gói active" value={billingOverview?.stats.subscriptions_active ?? 0} />
            <CounterCard label="Đơn pending" value={billingOverview?.stats.orders_pending ?? 0} />
            <CounterCard label="Credit dùng hôm nay" value={billingOverview?.stats.credits_used_today ?? 0} />
            <CounterCard
              label="Doanh thu (paid)"
              value={billingOverview?.stats.paid_revenue_vnd ?? 0}
              hint={`${billingOverview?.stats.paid_orders ?? 0} đơn đã thanh toán`}
            />
            <CounterCard label="Doanh thu hôm nay" value={billingOverview?.stats.revenue_today_vnd ?? 0} />
            <CounterCard label="Doanh thu tháng" value={billingOverview?.stats.revenue_month_vnd ?? 0} />
          </div>
          {(billingOverview?.stats.top_plans?.length ?? 0) > 0 ? (
            <p className="meta">
              Gói bán chạy:{" "}
              {billingOverview?.stats.top_plans
                ?.map((p) => `${p.plan_code} (${p.orders} · ${p.revenue_vnd.toLocaleString("vi-VN")}₫)`)
                .join(" · ")}
            </p>
          ) : null}

          <div className="section-head compact">
            <div>
              <p className="kicker">Bank</p>
              <h2>Tài khoản nhận chuyển khoản</h2>
            </div>
          </div>
          <div className="hub-actions" style={{ flexWrap: "wrap" }}>
            <input
              placeholder="Ngân hàng"
              value={bankForm.bank_name}
              onChange={(e) => setBankForm((p) => ({ ...p, bank_name: e.target.value }))}
            />
            <input
              placeholder="Số tài khoản"
              value={bankForm.bank_account}
              onChange={(e) => setBankForm((p) => ({ ...p, bank_account: e.target.value }))}
            />
            <input
              placeholder="Chủ tài khoản"
              value={bankForm.bank_holder}
              onChange={(e) => setBankForm((p) => ({ ...p, bank_holder: e.target.value }))}
            />
            <input
              placeholder="BIN VietQR (vd 970436)"
              value={bankForm.bank_bin}
              onChange={(e) => setBankForm((p) => ({ ...p, bank_bin: e.target.value }))}
            />
            <input
              placeholder="PayPal email"
              value={bankForm.paypal_email}
              onChange={(e) => setBankForm((p) => ({ ...p, paypal_email: e.target.value }))}
            />
            <input
              placeholder="USDT BEP20 (0x…)"
              value={bankForm.usdt_bep20}
              onChange={(e) => setBankForm((p) => ({ ...p, usdt_bep20: e.target.value }))}
              style={{ minWidth: "28em" }}
            />
          </div>
          <label>
            Nội dung hướng dẫn CK
            <textarea
              rows={2}
              value={bankForm.transfer_note}
              onChange={(e) => setBankForm((p) => ({ ...p, transfer_note: e.target.value }))}
            />
          </label>
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              setBusy(true);
              void saveAdminBillingSettings(bankForm)
                .then(() => {
                  setMessage("Đã lưu thông tin chuyển khoản.");
                  return refreshAll();
                })
                .catch((err) => setError(err instanceof Error ? err.message : "Lỗi lưu bank"))
                .finally(() => setBusy(false));
            }}
          >
            Lưu tài khoản nhận tiền
          </button>

          <div className="section-head compact">
            <div>
              <p className="kicker">Grant</p>
              <h2>Cấp credit</h2>
            </div>
          </div>
          <div className="hub-actions">
            <select value={grantUserId} onChange={(e) => setGrantUserId(e.target.value)}>
              <option value="">Chọn user…</option>
              {users.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.email} ({u.plan_code || "no plan"} · {u.credits_remaining ?? 0})
                </option>
              ))}
            </select>
            <input
              type="number"
              min={1}
              max={1000}
              value={grantCredits}
              onChange={(e) => setGrantCredits(Number(e.target.value) || 1)}
              style={{ width: "6rem" }}
            />
            <button
              type="button"
              disabled={busy || !grantUserId}
              onClick={() => {
                setBusy(true);
                void grantAdminCredits(grantUserId, { credits: grantCredits, note: "admin grant", extend_days: 14 })
                  .then(() => {
                    setMessage(`Đã cấp ${grantCredits} credit.`);
                    return refreshAll();
                  })
                  .catch((err) => setError(err instanceof Error ? err.message : "Lỗi grant"))
                  .finally(() => setBusy(false));
              }}
            >
              Cấp credit
            </button>
          </div>

          <div className="section-head compact">
            <div>
              <p className="kicker">Plans</p>
              <h2>Bảng gói</h2>
            </div>
          </div>
          <div className="job-table-wrap">
            <table className="job-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Tên</th>
                  <th>Credit</th>
                  <th>Ngày</th>
                  <th>Giá VND</th>
                  <th>Active</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {(billingOverview?.plans || []).map((plan) => {
                  const isEditing = editingPlanCode === plan.code;
                  return (
                    <tr key={plan.code}>
                      <td>
                        <code>{plan.code}</code>
                      </td>
                      <td>{plan.name}</td>
                      <td>
                        {isEditing ? (
                          <input
                            type="number"
                            min={1}
                            max={100000}
                            value={planForm.credits}
                            onChange={(e) => setPlanForm((prev) => ({ ...prev, credits: Number(e.target.value) || 1 }))}
                            style={{ width: "5.5rem" }}
                          />
                        ) : (
                          plan.credits
                        )}
                      </td>
                      <td>
                        {isEditing ? (
                          <input
                            type="number"
                            min={1}
                            max={3650}
                            value={planForm.period_days}
                            onChange={(e) => setPlanForm((prev) => ({ ...prev, period_days: Number(e.target.value) || 1 }))}
                            style={{ width: "5rem" }}
                          />
                        ) : (
                          plan.period_days
                        )}
                      </td>
                      <td>
                        {isEditing ? (
                          <input
                            type="number"
                            min={0}
                            max={1000000000}
                            step={1000}
                            value={planForm.price_vnd}
                            onChange={(e) => setPlanForm((prev) => ({ ...prev, price_vnd: Math.max(0, Number(e.target.value) || 0) }))}
                            style={{ width: "7.5rem" }}
                          />
                        ) : (
                          plan.price_vnd
                        )}
                      </td>
                      <td>
                        <StatusPill label={plan.active ? "on" : "off"} tone={plan.active ? "done" : "idle"} />
                      </td>
                      <td>
                        <div className="hub-actions">
                          {isEditing ? (
                            <>
                              <button
                                type="button"
                                disabled={busy}
                                onClick={() => {
                                  setBusy(true);
                                  void patchAdminBillingPlan(plan.code, planForm)
                                    .then(() => {
                                      setEditingPlanCode(null);
                                      setMessage(`Đã cập nhật gói ${plan.code}.`);
                                      return refreshAll();
                                    })
                                    .catch((err) => setError(err instanceof Error ? err.message : "Lỗi lưu gói"))
                                    .finally(() => setBusy(false));
                                }}
                              >
                                Lưu
                              </button>
                              <button
                                type="button"
                                className="ghost"
                                disabled={busy}
                                onClick={() => setEditingPlanCode(null)}
                              >
                                Hủy
                              </button>
                            </>
                          ) : (
                            <button
                              type="button"
                              className="ghost"
                              disabled={busy}
                              onClick={() => {
                                setEditingPlanCode(plan.code);
                                setPlanForm({
                                  credits: plan.credits,
                                  period_days: plan.period_days,
                                  price_vnd: plan.price_vnd,
                                });
                              }}
                            >
                              Sửa
                            </button>
                          )}
                          {plan.code !== "trial" ? (
                            <button
                              type="button"
                              className="ghost"
                              disabled={busy}
                              onClick={() => {
                                setBusy(true);
                                void patchAdminBillingPlan(plan.code, { active: !plan.active })
                                  .then(() => refreshAll())
                                  .catch((err) => setError(err instanceof Error ? err.message : "Lỗi plan"))
                                  .finally(() => setBusy(false));
                              }}
                            >
                              {plan.active ? "Tắt" : "Bật"}
                            </button>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="section-head compact">
            <div>
              <p className="kicker">Plans</p>
              <h2>Thêm gói mới</h2>
            </div>
          </div>
          <div className="hub-actions" style={{ flexWrap: "wrap" }}>
            <input
              placeholder="code"
              value={newPlan.code}
              onChange={(e) => setNewPlan((p) => ({ ...p, code: e.target.value }))}
            />
            <input
              placeholder="Tên"
              value={newPlan.name}
              onChange={(e) => setNewPlan((p) => ({ ...p, name: e.target.value }))}
            />
            <input
              type="number"
              placeholder="credits"
              value={newPlan.credits}
              onChange={(e) => setNewPlan((p) => ({ ...p, credits: Number(e.target.value) || 1 }))}
              style={{ width: "6rem" }}
            />
            <input
              type="number"
              placeholder="ngày"
              value={newPlan.period_days}
              onChange={(e) => setNewPlan((p) => ({ ...p, period_days: Number(e.target.value) || 1 }))}
              style={{ width: "5rem" }}
            />
            <input
              type="number"
              placeholder="giá VND"
              value={newPlan.price_vnd}
              onChange={(e) => setNewPlan((p) => ({ ...p, price_vnd: Number(e.target.value) || 0 }))}
              style={{ width: "8rem" }}
            />
            <button
              type="button"
              disabled={busy || !newPlan.code || !newPlan.name}
              onClick={() => {
                setBusy(true);
                void createAdminBillingPlan(newPlan)
                  .then(() => {
                    setMessage(`Đã tạo gói ${newPlan.code}.`);
                    setNewPlan({ code: "", name: "", credits: 30, period_days: 30, price_vnd: 299000 });
                    return refreshAll();
                  })
                  .catch((err) => setError(err instanceof Error ? err.message : "Lỗi tạo gói"))
                  .finally(() => setBusy(false));
              }}
            >
              Tạo gói
            </button>
          </div>

          <div className="section-head compact">
            <div>
              <p className="kicker">Orders</p>
              <h2>
                Đơn thanh toán ({billingOrders.length}/{orderTotal})
              </h2>
            </div>
            <div className="segmented" aria-label="Lọc đơn">
              {["all", "pending", "paid", "rejected", "canceled", "expired"].map((id) => (
                <button
                  key={id}
                  type="button"
                  className={orderFilter === id ? "active" : undefined}
                  onClick={() => setOrderFilter(id)}
                >
                  {id === "all" ? "Tất cả" : orderStatusLabel(id)}
                </button>
              ))}
            </div>
          </div>
          <div className="job-table-wrap">
            <table className="job-table">
              <thead>
                <tr>
                  <th>Tham chiếu</th>
                  <th>User</th>
                  <th>Gói</th>
                  <th>Số tiền</th>
                  <th>Trạng thái</th>
                  <th>Tạo lúc</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {billingOrders.map((order) => (
                  <tr key={order.id}>
                    <td>
                      <code>{order.reference_code || order.id}</code>
                    </td>
                    <td>{order.user_email || order.user_id}</td>
                    <td>{order.plan_code}</td>
                    <td>{order.amount_vnd.toLocaleString("vi-VN")}</td>
                    <td>
                      <StatusPill
                        label={orderStatusLabel(order.status)}
                        tone={toneForOrderStatus(order.status)}
                      />
                    </td>
                    <td>{formatDate(order.created_at)}</td>
                    <td>
                      {order.status === "pending" ? (
                        <div className="hub-actions">
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() => {
                              setBusy(true);
                              void patchAdminBillingOrder(order.id, { status: "paid" })
                                .then(() => {
                                  setMessage(`Đã duyệt đơn ${order.reference_code || order.id}.`);
                                  return refreshAll();
                                })
                                .catch((err) => setError(err instanceof Error ? err.message : "Lỗi duyệt"))
                                .finally(() => setBusy(false));
                            }}
                          >
                            Duyệt paid
                          </button>
                          <button
                            type="button"
                            className="ghost"
                            disabled={busy}
                            onClick={() => {
                              setBusy(true);
                              void patchAdminBillingOrder(order.id, {
                                status: "rejected",
                                admin_note: "rejected by admin",
                              })
                                .then(() => {
                                  setMessage(`Đã từ chối đơn ${order.id}.`);
                                  return refreshAll();
                                })
                                .catch((err) => setError(err instanceof Error ? err.message : "Lỗi từ chối"))
                                .finally(() => setBusy(false));
                            }}
                          >
                            Từ chối
                          </button>
                        </div>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      {tab === "support" ? (
        <section className="panel">
          <div className="section-head">
            <div>
              <p className="kicker">Support</p>
              <h2>Ticket hỗ trợ ({supportTickets.length})</h2>
            </div>
          </div>
          <div className="job-table-wrap">
            <table className="job-table">
              <thead>
                <tr>
                  <th>Mã</th>
                  <th>User</th>
                  <th>Loại</th>
                  <th>Tiêu đề</th>
                  <th>Trạng thái</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {supportTickets.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <code>{t.id}</code>
                    </td>
                    <td>{t.user_email || t.user_id}</td>
                    <td>{t.category}</td>
                    <td>{t.subject}</td>
                    <td>
                      <StatusPill label={ticketStatusLabel(t.status)} tone={toneForTicketStatus(t.status)} />
                    </td>
                    <td>
                      <button
                        type="button"
                        className="ghost"
                        onClick={() => {
                          void readSupportTicket(t.id).then(setSupportDetail);
                        }}
                      >
                        Xem
                      </button>
                      {t.status !== "closed" ? (
                        <button
                          type="button"
                          className="ghost"
                          disabled={busy}
                          onClick={() => {
                            setBusy(true);
                            void patchAdminSupportTicket(t.id, "closed")
                              .then(() => refreshAll())
                              .finally(() => setBusy(false));
                          }}
                        >
                          Đóng
                        </button>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {supportDetail ? (
            <div className="panel" style={{ marginTop: 16 }}>
              <h3>
                {supportDetail.ticket.subject} · <code>{supportDetail.ticket.id}</code>
              </h3>
              <div className="ledger-block">
                {supportDetail.messages.map((m) => (
                  <p key={m.id} className="meta">
                    <strong>{m.author_role}</strong> · {formatDate(m.created_at)}
                    <br />
                    {m.body}
                    {m.image_url ? (
                      <>
                        <br />
                        <img src={mediaUrl(m.image_url)} alt="" style={{ maxWidth: "100%", marginTop: 8 }} />
                      </>
                    ) : null}
                  </p>
                ))}
              </div>
              <label>
                Trạng thái
                <select
                  value={supportDetail.ticket.status}
                  disabled={busy}
                  onChange={(event) => {
                    const next = event.target.value;
                    setBusy(true);
                    void patchAdminSupportTicket(supportDetail.ticket.id, next)
                      .then(async () => {
                        setSupportDetail(await readSupportTicket(supportDetail.ticket.id));
                        return refreshAll();
                      })
                      .finally(() => setBusy(false));
                  }}
                >
                  <option value="pending">Chờ xử lý</option>
                  <option value="in_progress">Đang xử lý</option>
                  <option value="waiting_user">Chờ người dùng</option>
                  <option value="resolved">Đã giải quyết</option>
                  <option value="closed">Đã đóng</option>
                </select>
              </label>
              <textarea rows={3} value={supportReply} onChange={(e) => setSupportReply(e.target.value)} />
              <button
                type="button"
                disabled={busy || !supportReply.trim()}
                onClick={() => {
                  setBusy(true);
                  void replySupportTicket(supportDetail.ticket.id, supportReply.trim())
                    .then(async () => {
                      setSupportReply("");
                      setSupportDetail(await readSupportTicket(supportDetail.ticket.id));
                      return refreshAll();
                    })
                    .finally(() => setBusy(false));
                }}
              >
                Trả lời
              </button>
            </div>
          ) : null}
        </section>
      ) : null}

      {tab === "jobs" ? (
        <section className="panel">
          <div className="section-head">
            <div>
              <p className="kicker">Global Job Queue</p>
              <h2>Toàn bộ Công việc ({filteredJobs.length})</h2>
              <p className="panel-subtitle">Giám sát mọi job của người dùng và CLI, chạy lại job lỗi hoặc xóa job.</p>
            </div>
            <div className="segmented" aria-label="Lọc trạng thái job">
              {JOB_FILTERS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={jobFilter === item.id ? "on" : ""}
                  onClick={() => setJobFilter(item.id)}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          {filteredJobs.length === 0 ? (
            <p className="meta">Không có job nào trong bộ lọc này.</p>
          ) : (
            <div className="job-table-wrap">
              <table className="job-table">
                <thead>
                  <tr>
                    <th>Job</th>
                    <th>Người tạo</th>
                    <th>Định dạng</th>
                    <th>Bước</th>
                    <th>Trạng thái</th>
                    <th>Tiến độ</th>
                    <th>Dung lượng Local</th>
                    <th>Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredJobs.map((job) => {
                    const progress = progressFromJob(job.progress, job.status, job.stage);
                    const mp4Bytes = job.storage?.mp4_bytes ?? 0;
                    const totalBytes = job.storage?.total_bytes ?? 0;
                    return (
                      <tr key={job.id}>
                        <td>
                          <button type="button" className="table-link" onClick={() => go(`/watch/${job.id}`)}>
                            <strong>{jobTitle(job)}</strong>
                            <span>{job.id}</span>
                          </button>
                        </td>
                        <td>
                          <span className="table-mono">{job.user_email || job.user_id || "cli"}</span>
                        </td>
                        <td>
                          <span className="table-badge">{jobKind(job)}</span>
                        </td>
                        <td>{stageLabel(job.stage)}</td>
                        <td>
                          <StatusPill label={job.status} tone={toneForStatus(job.status)} />
                        </td>
                        <td>
                          <ProgressBar value={progress} label={progressCopy(job.progress, job.stage)} />
                        </td>
                        <td>
                          <span className="table-mono">
                            {mp4Bytes > 0 ? `MP4 ${formatBytes(mp4Bytes)}` : formatBytes(totalBytes)}
                          </span>
                        </td>
                        <td>
                          <div className="hub-actions">
                            <button type="button" className="ghost" onClick={() => go(`/watch/${job.id}`)}>
                              Xem
                            </button>
                            {job.status === "done" && job.storage?.mp4_ready ? (
                              <a className="button ghost" href={mediaUrl(`/jobs/${encodeURIComponent(job.id)}/download`)} download>
                                Tải MP4
                              </a>
                            ) : null}
                            {job.status === "failed" ? (
                              <button
                                type="button"
                                className="ghost"
                                disabled={busy}
                                onClick={() => {
                                  setBusy(true);
                                  void retryAdminJob(job.id)
                                    .then(() => {
                                      setMessage(`Đã đưa job ${job.id} vào hàng đợi chạy lại.`);
                                      return refreshAll();
                                    })
                                    .catch((err) => setError(err instanceof Error ? err.message : "Không chạy lại được job"))
                                    .finally(() => setBusy(false));
                                }}
                              >
                                Chạy lại
                              </button>
                            ) : null}
                            <button
                              type="button"
                              className="ghost"
                              disabled={busy}
                              onClick={() => {
                                setBusy(true);
                                void deleteAdminJob(job.id, false)
                                  .then((res) => {
                                    setMessage(`Đã xóa job ${job.id} (giải phóng ${formatBytes(res.freed_bytes)}).`);
                                    return refreshAll();
                                  })
                                  .catch((err) => setError(err instanceof Error ? err.message : "Không xóa được job"))
                                  .finally(() => setBusy(false));
                              }}
                            >
                              Xóa
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : null}

      {tab === "storage" ? (
        <section className="panel">
          <div className="section-head">
            <div>
              <p className="kicker">Local Video Storage Skill</p>
              <h2>Quản lý Lưu trữ Video Local ({storageData?.videos?.length ?? 0})</h2>
              <p className="panel-subtitle">
                Quản lý file MP4 và dữ liệu render trên ổ cứng máy chủ ({storageSummary?.data_dir}).
                {storageSummary?.orphan_job_ids?.length
                  ? ` Phát hiện ${storageSummary.orphan_job_ids.length} thư mục orphan chưa đồng bộ.`
                  : " Không có thư mục orphan."}
              </p>
            </div>
            <div className="hub-actions">
              <button
                type="button"
                disabled={busy}
                onClick={() => {
                  setBusy(true);
                  void cleanupAdminStorage({ remove_orphans: true, compact_done: true })
                    .then((res) => {
                      setMessage(
                        `Đã dọn dẹp ổ đĩa: giải phóng ${formatBytes(res.freed_bytes)} (${res.compacted_jobs.length} job gọn nhẹ, ${res.removed_orphans.length} orphan).`,
                      );
                      return refreshAll();
                    })
                    .catch((err) => setError(err instanceof Error ? err.message : "Lỗi dọn ổ đĩa"))
                    .finally(() => setBusy(false));
                }}
              >
                Dọn file tạm & Orphan
              </button>
            </div>
          </div>

          <div className="job-table-wrap">
            <table className="job-table">
              <thead>
                <tr>
                  <th>Video / Job</th>
                  <th>Người tạo</th>
                  <th>Trạng thái</th>
                  <th>MP4 Local</th>
                  <th>Stills / Refs</th>
                  <th>Tổng dung lượng</th>
                  <th>Thao tác lưu trữ</th>
                </tr>
              </thead>
              <tbody>
                {(storageData?.videos ?? []).map((item) => {
                  const st = item.storage;
                  return (
                    <tr key={item.id}>
                      <td>
                        <button type="button" className="table-link" onClick={() => go(item.watch_url)}>
                          <strong>{item.title}</strong>
                          <span>
                            {item.id} · {item.kind}
                          </span>
                        </button>
                      </td>
                      <td>
                        <span className="table-mono">{item.user_email || item.user_id || "cli"}</span>
                      </td>
                      <td>
                        <StatusPill
                          label={st.mp4_ready ? "MP4 ready" : st.local_exists ? item.status : "cloud-only"}
                          tone={st.mp4_ready ? "done" : "idle"}
                        />
                      </td>
                      <td>
                        <span className="table-mono">{st.mp4_ready ? formatBytes(st.mp4_bytes) : "0 B"}</span>
                      </td>
                      <td>
                        <span className="table-mono">{formatBytes((st.stills_bytes ?? 0) + (st.refs_bytes ?? 0))}</span>
                      </td>
                      <td>
                        <span className="table-mono">{formatBytes(st.total_bytes)}</span>
                      </td>
                      <td>
                        <div className="hub-actions">
                          {item.download_url ? (
                            <a className="button ghost" href={mediaUrl(item.download_url)} download>
                              Tải MP4
                            </a>
                          ) : null}
                          {st.local_exists ? (
                            <button
                              type="button"
                              className="ghost"
                              disabled={busy}
                              onClick={() => {
                                setBusy(true);
                                void compactJobStorage(item.id)
                                  .then((res) => {
                                    setMessage(`Đã thu gọn job ${item.id} (giải phóng ${formatBytes(res.freed_bytes)}).`);
                                    return refreshAll();
                                  })
                                  .catch((err) => setError(err instanceof Error ? err.message : "Lỗi thu gọn job"))
                                  .finally(() => setBusy(false));
                              }}
                            >
                              Thu gọn
                            </button>
                          ) : null}
                          {st.local_exists ? (
                            <button
                              type="button"
                              className="ghost"
                              disabled={busy}
                              onClick={() => {
                                setBusy(true);
                                void deleteAdminJob(item.id, true)
                                  .then((res) => {
                                    setMessage(
                                      `Đã xóa file local của job ${item.id} (${formatBytes(res.freed_bytes)}), giữ lại lịch sử trên Cloudflare D1.`,
                                    );
                                    return refreshAll();
                                  })
                                  .catch((err) => setError(err instanceof Error ? err.message : "Lỗi xóa file local"))
                                  .finally(() => setBusy(false));
                              }}
                            >
                              Xóa file đĩa
                            </button>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}
    </section>
  );
}
