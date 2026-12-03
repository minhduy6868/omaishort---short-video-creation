import { useCallback, useEffect, useMemo, useState } from "react";
import { deleteJob, listJobs, mediaUrl, pauseJob } from "../api";
import { CounterCard, PageHeader, ProgressBar, StatusPill, progressCopy, progressFromJob, stageLabel, toneForStatus } from "../components";
import { SITE_CONFIG } from "../config/site";
import { useNav } from "../nav";
import { useSession } from "../session";
import type { Job, VideoKind } from "../types";

type StatusFilter = "all" | "running" | "paused" | "done" | "failed";

const FILTERS: { id: StatusFilter; label: string }[] = [
  { id: "all", label: "Tất cả" },
  { id: "running", label: "Đang chạy" },
  { id: "paused", label: "Tạm dừng" },
  { id: "done", label: "Đã xong" },
  { id: "failed", label: "Lỗi" },
];

const CREATE_LINKS: { href: string; kind: VideoKind; title: string; copy: string; icon: string }[] = [
  {
    href: "/drama",
    kind: "drama",
    title: "Drama",
    copy: "Kịch bản 5 nhịp, khóa khuôn mặt Character Bible, dựng still và motion.",
    icon: "M15.91 11.672a.375.375 0 0 1 0 .656l-6.54 3.78a.375.375 0 0 1-.563-.328V8.22a.375.375 0 0 1 .563-.327l6.54 3.78Z",
  },
  {
    href: "/news",
    kind: "news",
    title: "News",
    copy: "Dán URL bài báo hoặc bản tin, dựng 5 nhịp biên tập với ảnh báo chí.",
    icon: "M12 7.5h1.5m-1.5 3h1.5m-7.5 3h7.5m-7.5 3h7.5m3-9h3.375c.621 0 1.125.504 1.125 1.125V18a2.25 2.25 0 0 1-2.25 2.25M16.5 7.5V18a2.25 2.25 0 0 0 2.25 2.25M16.5 7.5V4.875c0-.621-.504-1.125-1.125-1.125H4.125C3.504 3.75 3 4.254 3 4.875V18a2.25 2.25 0 0 0 2.25 2.25h13.5",
  },
  {
    href: "/knowledge",
    kind: "knowledge",
    title: "Kiến thức",
    copy: "Thuyết minh chủ đề hoặc GitHub repo bằng giọng đọc và tư liệu trực quan.",
    icon: "M4.26 10.147a60.438 60.438 0 0 0-.491 6.347A48.62 48.62 0 0 1 12 20.904a48.62 48.62 0 0 1 8.232-4.41 60.46 60.46 0 0 0-.491-6.347m-15.482 0a50.636 50.636 0 0 0-2.658-.813A59.906 59.906 0 0 1 12 3.493a59.903 59.903 0 0 1 10.399 5.84c-.896.248-1.783.52-2.658.814m-15.482 0A50.717 50.717 0 0 1 12 13.489a50.702 50.702 0 0 1 7.74-3.342",
  },
];

function isRunning(job: Job): boolean {
  return job.status === "running" || job.status === "queued";
}

function formatDate(value?: string): string {
  if (!value) return "Chưa có";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function jobKind(job: Job): string {
  return job.storyboard?.kind || (typeof job.input?.kind === "string" ? job.input.kind : "short");
}

function jobTitle(job: Job): string {
  return job.storyboard?.title || (typeof job.input?.genre === "string" ? `${jobKind(job)} · ${job.input.genre}` : job.id);
}

function formatBytes(bytes?: number): string {
  const val = bytes ?? 0;
  if (!val) return "—";
  if (val < 1024) return `${val} B`;
  if (val < 1024 * 1024) return `${Math.round(val / 1024)} KB`;
  return `${(val / (1024 * 1024)).toFixed(1)} MB`;
}

export function WorkPage() {
  const { go } = useNav();
  const { user } = useSession();
  const [jobs, setJobs] = useState<Job[] | null>(null);
  const [filter, setFilter] = useState<StatusFilter>("all");
  const [query, setQuery] = useState("");
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const rows = await listJobs();
      setJobs(rows);
      setLastUpdated(new Date());
      setLoadError(null);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : "Không tải được danh sách job");
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const running = (jobs ?? []).some(isRunning);

  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(() => {
      if (!document.hidden) void refresh();
    }, 4000);
    const onVisible = () => {
      if (!document.hidden) void refresh();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [refresh, running]);

  const counts = useMemo(() => {
    const rows = jobs ?? [];
    return {
      total: rows.length,
      running: rows.filter(isRunning).length,
      paused: rows.filter((job) => job.status === "paused").length,
      done: rows.filter((job) => job.status === "done").length,
      failed: rows.filter((job) => job.status === "failed").length,
      drama: rows.filter((job) => jobKind(job) === "drama").length,
      news: rows.filter((job) => jobKind(job) === "news").length,
      knowledge: rows.filter((job) => jobKind(job) === "knowledge").length,
    };
  }, [jobs]);

  const filteredJobs = useMemo(() => {
    const rows = jobs ?? [];
    const byStatus =
      filter === "all"
        ? rows
        : filter === "running"
          ? rows.filter(isRunning)
          : rows.filter((job) => job.status === filter);
    const q = query.trim().toLowerCase();
    if (!q) return byStatus;
    return byStatus.filter(
      (job) =>
        jobTitle(job).toLowerCase().includes(q) ||
        job.id.toLowerCase().includes(q) ||
        jobKind(job).toLowerCase().includes(q),
    );
  }, [filter, jobs, query]);

  const webPortal = SITE_CONFIG.isWebPortal;
  const lowCredits =
    user && user.role !== "operator" && (user.billing?.credits_remaining ?? 0) <= 1;

  return (
    <section className="page-stack">
      <PageHeader
        kicker={webPortal ? "Web Portal · Thống kê" : "Workspace Overview"}
        title={webPortal ? "Thống kê & Tổng quan" : "Việc của tôi"}
        lede={
          webPortal
            ? "Theo dõi thống kê video đã dựng trên Desktop Tool, số dư credit và gói cước của bạn."
            : "Quản lý hàng đợi dựng video, giám sát tiến trình pipeline 7 bước và tải file MP4."
        }
        actions={
          webPortal ? (
            <>
              <button type="button" className="ghost" onClick={() => void refresh()}>
                Làm mới
              </button>
              <button type="button" className="ghost" onClick={() => go("/account")}>
                Mua gói / Credit
              </button>
              <a className="button" href={SITE_CONFIG.desktopDownloadUrl} rel="noopener noreferrer">
                Tải Tool tạo video
              </a>
            </>
          ) : (
            <>
              <button type="button" className="ghost" onClick={() => void refresh()}>
                Làm mới
              </button>
              <button type="button" onClick={() => go("/drama")}>
                + Tạo video mới
              </button>
            </>
          )
        }
        meta={lastUpdated ? <span className="sync-meta">Đồng bộ lúc {formatDate(lastUpdated.toISOString())}</span> : null}
      />

      {webPortal ? (
        <div className="counter-grid">
          <CounterCard
            label="Tổng video đã dựng"
            value={counts.total}
            hint={`${counts.drama} Drama · ${counts.news} News · ${counts.knowledge} Kiến thức`}
          />
          <CounterCard label="Hoàn tất" value={counts.done} hint="Đã xuất MP4 trên Tool" />
          <CounterCard
            label="Credit còn lại"
            value={user?.role === "operator" ? "∞" : (user?.billing?.credits_remaining ?? 0)}
            hint={
              user?.role === "operator"
                ? "Tài khoản quản trị"
                : `${user?.billing?.status === "trial" ? "Trial" : (user?.billing?.plan_code || "chưa có gói")} · tổng ${user?.billing?.credits_total ?? 0}`
            }
          />
          <CounterCard
            label="Đang chạy / Lỗi"
            value={counts.running + counts.failed}
            hint={counts.running > 0 ? `${counts.running} đang chạy · ${counts.failed} lỗi` : `${counts.failed} cần kiểm tra`}
          />
        </div>
      ) : (
        <div className="counter-grid">
          <CounterCard label="Tổng số job" value={counts.total} hint="Trong workspace" />
          <CounterCard
            label="Đang xử lý"
            value={counts.running}
            hint={counts.paused > 0 ? `${counts.paused} đang tạm dừng sửa` : "Pipeline đang chạy"}
          />
          <CounterCard label="Hoàn tất" value={counts.done} hint="Sẵn sàng tải MP4" />
          <CounterCard label="Cần kiểm tra" value={counts.failed} hint="Xem log tại Watch" />
        </div>
      )}

      {lowCredits ? (
        <div className="credit-banner">
          <div>
            <strong>
              {(user?.billing?.credits_remaining ?? 0) === 0
                ? "Tài khoản đã hết lượt tạo video"
                : "Bạn chỉ còn 1 credit tạo video"}
            </strong>
            <p className="meta">
              Gói hiện tại: {user?.billing?.plan_code || "chưa kích hoạt"}. Nâng cấp gói hoặc xem lịch sử credit ở trang Tài khoản.
            </p>
          </div>
          <button type="button" onClick={() => go("/account")}>
            Xem gói & Nâng cấp
          </button>
        </div>
      ) : null}

      {webPortal ? (
        <div className="credit-banner">
          <div>
            <strong>Muốn tạo video mới? Tải omaishort Desktop Tool</strong>
            <p className="meta">
              Trang web chỉ dùng để thống kê, quản lý tài khoản và mua gói credit. Để tạo video Drama, News hoặc Kiến thức
              bằng AI Hub (ChatGPT, Muse, Grok, ElevenLabs) và xuất MP4 trực tiếp trên máy, hãy tải bản Desktop và đăng nhập cùng tài khoản này.
            </p>
          </div>
          <div className="hub-actions">
            <a className="button" href={SITE_CONFIG.desktopDownloadUrl} rel="noopener noreferrer">
              Tải cho Windows (.zip)
            </a>
            <button type="button" className="ghost" onClick={() => go("/download")}>
              Hướng dẫn cài Tool
            </button>
          </div>
        </div>
      ) : (
        <div className="quick-create-grid">
          {CREATE_LINKS.map((link) => (
            <button key={link.href} type="button" className="quick-create-card" onClick={() => go(link.href)}>
              <div className="quick-card-head">
                <div className="quick-card-icon" aria-hidden="true">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d={link.icon} />
                  </svg>
                </div>
                <span className="quick-card-action">Tạo mới →</span>
              </div>
              <div className="quick-card-body">
                <strong>{link.title}</strong>
                <small>{link.copy}</small>
              </div>
            </button>
          ))}
        </div>
      )}

      <section className="panel queue-panel">
        <div className="section-head">
          <div>
            <h2>{webPortal ? "Lịch sử video đã đồng bộ" : "Danh sách công việc"}</h2>
            <p className="panel-subtitle">
              {webPortal
                ? "Thống kê các video bạn đã dựng trên Desktop Tool (file MP4 được lưu trực tiếp trên máy đã render)."
                : "Bấm vào tên job để mở màn hình giám sát chi tiết."}
            </p>
          </div>
          <div className="queue-tools">
            <input
              type="search"
              className="queue-search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Tìm theo tên job, mã hoặc loại…"
              aria-label="Tìm kiếm job"
            />
            <div className="segmented" aria-label="Lọc trạng thái">
              {FILTERS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={filter === item.id ? "on" : ""}
                  onClick={() => setFilter(item.id)}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {jobs === null && !loadError ? <p className="meta">Đang tải danh sách job…</p> : null}
        {loadError ? <p className="err">{loadError}</p> : null}
        {jobs && jobs.length === 0 ? (
          <div className="empty-panel">
            <div className="empty-icon" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="4" width="18" height="16" rx="2" />
                <path d="m10 9 5 3-5 3V9Z" />
              </svg>
            </div>
            <div className="empty-text">
              <strong>{webPortal ? "Chưa có video nào đồng bộ từ Desktop Tool" : "Chưa có video nào trong danh sách"}</strong>
              <p>
                {webPortal
                  ? "Tải omaishort Desktop Tool về máy, đăng nhập bằng tài khoản này và tạo video đầu tiên — lịch sử & thống kê sẽ tự động hiển thị tại đây."
                  : "Chọn một trong ba định dạng (Drama, News, hoặc Kiến thức) ở trên để bắt đầu dựng video đầu tiên."}
              </p>
            </div>
            <div className="empty-actions">
              {webPortal ? (
                <>
                  <a className="button" href={SITE_CONFIG.desktopDownloadUrl} rel="noopener noreferrer">
                    Tải Desktop Tool (.zip)
                  </a>
                  <button type="button" className="ghost" onClick={() => go("/account")}>
                    Xem gói & Mua credit
                  </button>
                </>
              ) : (
                <>
                  <button type="button" onClick={() => go("/drama")}>
                    Tạo Drama
                  </button>
                  <button type="button" className="ghost" onClick={() => go("/news")}>
                    Tạo News
                  </button>
                  <button type="button" className="ghost" onClick={() => go("/knowledge")}>
                    Tạo Kiến thức
                  </button>
                </>
              )}
            </div>
          </div>
        ) : null}
        {jobs && jobs.length > 0 && filteredJobs.length === 0 ? (
          <p className="meta">Không có job nào khớp với bộ lọc hiện tại.</p>
        ) : null}
        {filteredJobs.length > 0 ? (
          <div className="job-table-wrap">
            <table className="job-table">
              <thead>
                <tr>
                  <th>Job</th>
                  <th>Định dạng</th>
                  <th>Bước hiện tại</th>
                  <th>Trạng thái</th>
                  <th>Tiến độ</th>
                  <th>Cập nhật</th>
                  <th>Chuyển động / MP4</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {filteredJobs.map((job) => {
                  const motion = job.artifacts?.motion_mode || "pending";
                  const progress = progressFromJob(job.progress, job.status, job.stage);
                  const mp4Bytes = job.storage?.mp4_bytes;
                  return (
                    <tr key={job.id}>
                      <td>
                        <button type="button" className="table-link" onClick={() => go(`/watch/${job.id}`)}>
                          <strong>{jobTitle(job)}</strong>
                          <span>{job.id}</span>
                        </button>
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
                      <td>{formatDate(job.updated_at || job.created_at)}</td>
                      <td>
                        <span className="table-mono">
                          {motion}
                          {mp4Bytes ? ` · ${formatBytes(mp4Bytes)}` : ""}
                        </span>
                      </td>
                      <td>
                        <div className="hub-actions">
                          <button type="button" className="ghost" onClick={() => go(`/watch/${job.id}`)}>
                            {webPortal
                              ? "Xem chi tiết"
                              : job.status === "done"
                                ? "Chỉnh sửa / Xem"
                                : job.status === "paused"
                                  ? "Sửa & Xuất MP4"
                                  : "Xem & Sửa"}
                          </button>
                          {!webPortal && isRunning(job) ? (
                            <button
                              type="button"
                              className="ghost"
                              onClick={() => {
                                void pauseJob(job.id)
                                  .then(() => go(`/watch/${job.id}`))
                                  .catch((err) =>
                                    setLoadError(err instanceof Error ? err.message : "Không tạm dừng được job"),
                                  );
                              }}
                            >
                              Tạm dừng & Sửa
                            </button>
                          ) : null}
                          {job.status === "done" && job.storage?.mp4_ready ? (
                            <a className="button ghost" href={mediaUrl(`/jobs/${encodeURIComponent(job.id)}/download`)} download>
                              Tải MP4
                            </a>
                          ) : job.status === "done" ? (
                            <span className="table-badge" title="File MP4 nằm trên ổ cứng máy đã render job này">
                              MP4 ở máy gốc
                            </span>
                          ) : null}
                          <button
                            type="button"
                            className="ghost"
                            onClick={() => {
                              void deleteJob(job.id, false)
                                .then(() => refresh())
                                .catch((err) => setLoadError(err instanceof Error ? err.message : "Không xóa được job"));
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
        ) : null}
      </section>
    </section>
  );
}
