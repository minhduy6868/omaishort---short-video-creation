import { FormEvent, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import {
  createSupportTicket,
  deleteSupportTicket,
  listSupportTickets,
  mediaUrl,
  patchSupportTicket,
  readSupportContact,
  readSupportTicket,
  replySupportTicket,
  type SupportMessage,
  type SupportTicket,
  type TicketCapabilities,
} from "../api";
import { ConfirmDialog, PageHeader, StatusPill, ticketStatusLabel, toneForTicketStatus } from "../components";

const CATEGORY_OPTIONS = [
  { id: "account", label: "Tài khoản" },
  { id: "billing", label: "Gói dịch vụ" },
  { id: "payment", label: "Thanh toán" },
  { id: "bug", label: "Lỗi hệ thống" },
  { id: "other", label: "Khác" },
];

function ticketStatusKey(status?: string | null): string {
  const st = (status || "").trim().toLowerCase();
  if (st === "open") return "pending";
  if (st === "answered") return "waiting_user";
  return st;
}

function ticketCaps(ticket: SupportTicket): TicketCapabilities {
  const st = ticketStatusKey(ticket.status);
  return {
    can_edit: st === "pending",
    can_delete: st === "pending",
    can_reply: st === "pending" || st === "in_progress" || st === "waiting_user",
    can_confirm: st === "resolved",
    can_reopen: st === "resolved",
  };
}

function TrashIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
      <path d="M4 7h16" />
      <path d="M9 7V5h6v2" />
      <path d="M8 7l1 13h6l1-13" />
      <path d="M10 11v6M14 11v6" />
    </svg>
  );
}

function readImageDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("Không đọc được ảnh"));
    reader.readAsDataURL(file);
  });
}

export function SupportPage() {
  const [contact, setContact] = useState<{ support_email?: string | null; support_zalo_url?: string | null }>({});
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [detail, setDetail] = useState<{ ticket: SupportTicket; messages: SupportMessage[] } | null>(null);
  const [category, setCategory] = useState("billing");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [editCategory, setEditCategory] = useState("billing");
  const [editSubject, setEditSubject] = useState("");
  const [editBody, setEditBody] = useState("");
  const [reply, setReply] = useState("");
  const [replyImage, setReplyImage] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null);

  function refresh() {
    void listSupportTickets().then(setTickets);
    void readSupportContact().then(setContact).catch(() => undefined);
  }

  useEffect(() => {
    refresh();
  }, []);

  useEffect(() => {
    if (!detail || pendingDeleteId) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !busy) setDetail(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [detail, pendingDeleteId, busy]);

  function applyDetail(next: { ticket: SupportTicket; messages: SupportMessage[] }) {
    setDetail(next);
    setEditCategory(next.ticket.category);
    setEditSubject(next.ticket.subject);
    setEditBody(next.messages[0]?.body || "");
  }

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      const created = await createSupportTicket({ category, subject, body });
      setSubject("");
      setBody("");
      setMessage(`Đã tạo ticket ${created.ticket.id}`);
      refresh();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Không tạo được ticket");
    } finally {
      setBusy(false);
    }
  }

  const caps = detail ? ticketCaps(detail.ticket) : null;

  function onDelete(id: string) {
    setPendingDeleteId(id);
  }

  function confirmDelete() {
    const id = pendingDeleteId;
    if (!id) return;
    setBusy(true);
    setMessage(null);
    void deleteSupportTicket(id)
      .then(() => {
        if (detail?.ticket.id === id) setDetail(null);
        setPendingDeleteId(null);
        refresh();
        setMessage("Đã xóa ticket");
      })
      .catch((err) => setMessage(err instanceof Error ? err.message : "Không xóa được"))
      .finally(() => setBusy(false));
  }

  return (
    <section className="page-stack">
      <PageHeader
        kicker="Hỗ trợ"
        title="Liên hệ & ticket"
        lede="Gửi yêu cầu về tài khoản, gói, thanh toán hoặc lỗi hệ thống."
      />

      <section className="panel">
        <p className="meta">
          {contact.support_email ? (
            <>
              Email: <a href={`mailto:${contact.support_email}`}>{contact.support_email}</a>
            </>
          ) : (
            "Email hỗ trợ chưa cấu hình (SUPPORT_EMAIL)."
          )}
          {contact.support_zalo_url ? (
            <>
              {" · "}
              <a href={contact.support_zalo_url} target="_blank" rel="noopener noreferrer">
                Zalo
              </a>
            </>
          ) : null}
        </p>
      </section>

      <section className="panel">
        <h2>Tạo ticket mới</h2>
        <form className="support-form" onSubmit={(e) => void onCreate(e)}>
          <label>
            Loại
            <select value={category} onChange={(e) => setCategory(e.target.value)}>
              {CATEGORY_OPTIONS.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Tiêu đề
            <input value={subject} onChange={(e) => setSubject(e.target.value)} required minLength={3} />
          </label>
          <label>
            Nội dung
            <textarea value={body} onChange={(e) => setBody(e.target.value)} required minLength={5} rows={4} />
          </label>
          {message ? <p className="meta">{message}</p> : null}
          <button type="submit" disabled={busy}>
            Gửi ticket
          </button>
        </form>
      </section>

      <section className="panel">
        <h2>Ticket của bạn</h2>
        <div className="job-table-wrap">
          <table className="job-table">
            <thead>
              <tr>
                <th>Mã</th>
                <th>Tiêu đề</th>
                <th>Trạng thái</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {tickets.map((t) => (
                <tr key={t.id}>
                  <td>
                    <code>{t.id}</code>
                  </td>
                  <td>{t.subject}</td>
                  <td>
                    <StatusPill label={ticketStatusLabel(t.status)} tone={toneForTicketStatus(t.status)} />
                  </td>
                  <td>
                    <div className="ticket-actions">
                      <button
                        type="button"
                        className="ghost"
                        onClick={() => {
                          void readSupportTicket(t.id).then(applyDetail);
                        }}
                      >
                        Xem
                      </button>
                      {ticketCaps(t).can_delete ? (
                        <button
                          type="button"
                          className="ghost ticket-icon-btn"
                          disabled={busy}
                          title="Xóa ticket"
                          aria-label="Xóa ticket"
                          onClick={() => onDelete(t.id)}
                        >
                          <TrashIcon />
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {detail && typeof document !== "undefined"
        ? createPortal(
            <div
              className="confirm-overlay ticket-overlay"
              role="presentation"
              onClick={(event) => {
                if (event.target === event.currentTarget && !busy && !pendingDeleteId) setDetail(null);
              }}
            >
              <div className="ticket-dialog" role="dialog" aria-modal="true" aria-labelledby="ticket-dialog-title">
          <div className="ticket-dialog-head">
            <h2 id="ticket-dialog-title">
              {detail.ticket.subject} · <code>{detail.ticket.id}</code>
            </h2>
            <button
              type="button"
              className="ghost ticket-icon-btn"
              aria-label="Đóng"
              onClick={() => {
                if (!busy) setDetail(null);
              }}
            >
              Đóng
            </button>
          </div>
          <p className="meta">
            <StatusPill label={ticketStatusLabel(detail.ticket.status)} tone={toneForTicketStatus(detail.ticket.status)} />
            {" · "}
            {CATEGORY_OPTIONS.find((c) => c.id === detail.ticket.category)?.label}
          </p>
          {message ? <p className="meta">{message}</p> : null}
          {caps?.can_edit ? (
            <form
              onSubmit={(event) => {
                event.preventDefault();
                setBusy(true);
                void patchSupportTicket(detail.ticket.id, {
                  category: editCategory,
                  subject: editSubject,
                  body: editBody,
                })
                  .then((next) => {
                    applyDetail(next);
                    refresh();
                    setMessage("Đã lưu ticket");
                  })
                  .catch((err) => setMessage(err instanceof Error ? err.message : "Không lưu được"))
                  .finally(() => setBusy(false));
              }}
            >
              <label>
                Loại
                <select value={editCategory} onChange={(e) => setEditCategory(e.target.value)}>
                  {CATEGORY_OPTIONS.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Tiêu đề
                <input value={editSubject} onChange={(e) => setEditSubject(e.target.value)} required minLength={3} />
              </label>
              <label>
                Nội dung gốc
                <textarea value={editBody} onChange={(e) => setEditBody(e.target.value)} required minLength={5} rows={4} />
              </label>
              <div className="ticket-form-actions">
                <button type="submit" disabled={busy}>
                  Lưu chỉnh sửa
                </button>
              </div>
            </form>
          ) : null}
          {detail.messages.map((m, index) => (
            <p key={m.id} className="meta">
              <strong>{m.author_role}</strong>
              {index === 0 ? " · nội dung gốc" : ""}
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
          {caps?.can_reply ? (
            <div className="ticket-reply">
              <p className="meta">
                {detail.ticket.status === "in_progress"
                  ? "Ticket đang xử lý — không sửa nội dung gốc, có thể gửi thêm tin nhắn."
                  : detail.ticket.status === "waiting_user"
                    ? "Hỗ trợ đang chờ bạn: phản hồi, bổ sung thông tin hoặc hình ảnh."
                    : "Có thể gửi thêm tin nhắn khi ticket còn chờ xử lý."}
              </p>
              <textarea rows={3} value={reply} onChange={(e) => setReply(e.target.value)} />
              <label>
                Hình ảnh (tuỳ chọn)
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp,image/gif"
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (!file) {
                      setReplyImage(null);
                      return;
                    }
                    void readImageDataUrl(file).then(setReplyImage).catch((err) => {
                      setMessage(err instanceof Error ? err.message : "Không đọc được ảnh");
                    });
                  }}
                />
              </label>
              <div className="ticket-form-actions">
                <button
                  type="button"
                  disabled={busy || (!reply.trim() && !replyImage)}
                  onClick={() => {
                    setBusy(true);
                    void replySupportTicket(detail.ticket.id, reply.trim(), replyImage)
                      .then(async () => {
                        setReply("");
                        setReplyImage(null);
                        applyDetail(await readSupportTicket(detail.ticket.id));
                        refresh();
                      })
                      .catch((err) => setMessage(err instanceof Error ? err.message : "Không gửi được"))
                      .finally(() => setBusy(false));
                  }}
                >
                  Gửi phản hồi
                </button>
              </div>
            </div>
          ) : null}
          {caps?.can_confirm || caps?.can_reopen ? (
            <div className="hub-actions" style={{ marginTop: 12 }}>
              {caps.can_confirm ? (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    setBusy(true);
                    void patchSupportTicket(detail.ticket.id, { action: "confirm" })
                      .then((next) => {
                        applyDetail(next);
                        refresh();
                      })
                      .finally(() => setBusy(false));
                  }}
                >
                  Xác nhận đã giải quyết
                </button>
              ) : null}
              {caps.can_reopen ? (
                <button
                  type="button"
                  className="ghost"
                  disabled={busy}
                  onClick={() => {
                    setBusy(true);
                    void patchSupportTicket(detail.ticket.id, { action: "reopen" })
                      .then((next) => {
                        applyDetail(next);
                        refresh();
                      })
                      .finally(() => setBusy(false));
                  }}
                >
                  Mở lại ticket
                </button>
              ) : null}
            </div>
          ) : null}
          {detail.ticket.status === "closed" ? <p className="meta">Ticket đã đóng. Chỉ xem lịch sử, không sửa hoặc xóa.</p> : null}
              </div>
            </div>,
            document.body,
          )
        : null}

      <ConfirmDialog
        open={Boolean(pendingDeleteId)}
        title="Xóa ticket?"
        body="Ticket đang chờ xử lý sẽ bị xóa. Không hoàn tác được."
        error={pendingDeleteId ? message : null}
        confirmLabel="Xóa"
        cancelLabel="Hủy"
        busy={busy}
        onConfirm={confirmDelete}
        onCancel={() => {
          if (!busy) {
            setPendingDeleteId(null);
            setMessage(null);
          }
        }}
      />
    </section>
  );
}
