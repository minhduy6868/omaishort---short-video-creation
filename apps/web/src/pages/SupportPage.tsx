import { FormEvent, useEffect, useState } from "react";
import {
  createSupportTicket,
  listSupportTickets,
  readSupportContact,
  readSupportTicket,
  replySupportTicket,
  type SupportMessage,
  type SupportTicket,
} from "../api";
import { PageHeader, StatusPill } from "../components";

export function SupportPage() {
  const [contact, setContact] = useState<{ support_email?: string | null; support_zalo_url?: string | null }>({});
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [detail, setDetail] = useState<{ ticket: SupportTicket; messages: SupportMessage[] } | null>(null);
  const [category, setCategory] = useState("billing");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [reply, setReply] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function refresh() {
    void listSupportTickets().then(setTickets);
    void readSupportContact().then(setContact).catch(() => undefined);
  }

  useEffect(() => {
    refresh();
  }, []);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      const created = await createSupportTicket({ category, subject, body });
      setSubject("");
      setBody("");
      setDetail(created);
      setMessage(`Đã tạo ticket ${created.ticket.id}`);
      refresh();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Không tạo được ticket");
    } finally {
      setBusy(false);
    }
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
              <a href={contact.support_zalo_url} target="_blank" rel="noreferrer">
                Zalo
              </a>
            </>
          ) : null}
        </p>
      </section>

      <section className="panel">
        <h2>Tạo ticket mới</h2>
        <form onSubmit={(e) => void onCreate(e)}>
          <label>
            Loại
            <select value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="account">Tài khoản</option>
              <option value="billing">Gói dịch vụ</option>
              <option value="payment">Thanh toán</option>
              <option value="bug">Lỗi hệ thống</option>
              <option value="other">Khác</option>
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
                    <StatusPill label={t.status} tone={t.status === "closed" ? "done" : "running"} />
                  </td>
                  <td>
                    <button
                      type="button"
                      className="ghost"
                      onClick={() => {
                        void readSupportTicket(t.id).then(setDetail);
                      }}
                    >
                      Xem
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {detail ? (
        <section className="panel">
          <h2>
            {detail.ticket.subject} · <code>{detail.ticket.id}</code>
          </h2>
          {detail.messages.map((m) => (
            <p key={m.id} className="meta">
              <strong>{m.author_role}</strong>
              <br />
              {m.body}
            </p>
          ))}
          {detail.ticket.status !== "closed" ? (
            <>
              <textarea rows={3} value={reply} onChange={(e) => setReply(e.target.value)} />
              <button
                type="button"
                disabled={busy || !reply.trim()}
                onClick={() => {
                  setBusy(true);
                  void replySupportTicket(detail.ticket.id, reply.trim())
                    .then(async () => {
                      setReply("");
                      setDetail(await readSupportTicket(detail.ticket.id));
                    })
                    .finally(() => setBusy(false));
                }}
              >
                Gửi phản hồi
              </button>
            </>
          ) : null}
        </section>
      ) : null}
    </section>
  );
}
