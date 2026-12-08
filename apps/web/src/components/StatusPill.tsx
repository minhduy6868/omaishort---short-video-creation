type StatusTone = "idle" | "running" | "done" | "failed" | "accent";

type StatusPillProps = {
  label: string;
  tone?: StatusTone;
  title?: string;
};

export function toneForStatus(status?: string | null): StatusTone {
  if (!status) return "idle";
  if (status === "done") return "done";
  if (status === "failed") return "failed";
  if (status === "paused") return "accent";
  if (status === "queued") return "idle";
  return "running";
}

const ORDER_STATUS_VI: Record<string, string> = {
  pending: "Chờ thanh toán",
  paid: "Đã thanh toán",
  expired: "Hết hạn",
  canceled: "Đã hủy",
  cancelled: "Đã hủy",
  rejected: "Từ chối",
  failed: "Thất bại",
};

export function orderStatusLabel(status?: string | null): string {
  const key = (status || "").trim().toLowerCase();
  return ORDER_STATUS_VI[key] || status || "—";
}

export function toneForOrderStatus(status?: string | null): StatusTone {
  const key = (status || "").trim().toLowerCase();
  if (key === "paid") return "done";
  if (key === "pending") return "running";
  if (key === "failed" || key === "rejected") return "failed";
  return "idle";
}

const TICKET_STATUS_VI: Record<string, string> = {
  pending: "Chờ xử lý",
  open: "Chờ xử lý",
  in_progress: "Đang xử lý",
  waiting_user: "Chờ người dùng",
  answered: "Chờ người dùng",
  resolved: "Đã giải quyết",
  closed: "Đã đóng",
};

export function ticketStatusLabel(status?: string | null): string {
  const key = (status || "").trim().toLowerCase();
  return TICKET_STATUS_VI[key] || status || "—";
}

export function toneForTicketStatus(status?: string | null): StatusTone {
  const key = (status || "").trim().toLowerCase();
  if (key === "closed" || key === "resolved") return "done";
  if (key === "pending" || key === "open") return "idle";
  if (key === "waiting_user" || key === "answered") return "accent";
  return "running";
}

export function StatusPill({ label, tone = "idle", title }: StatusPillProps) {
  return (
    <span className={`status-pill ${tone}`} title={title}>
      {label}
    </span>
  );
}
