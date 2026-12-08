import { PageHeader } from "../components";
import { SITE_CONFIG } from "../config/site";
import { useSession } from "../session";
import type { VideoKind } from "../types";

const KIND_LABELS: Record<VideoKind, string> = { drama: "Drama", news: "News", knowledge: "Kiến thức" };
const STEPS = [
  { title: "Tải và giải nén", copy: "Mở Omaishort.bat trong gói Windows. Python và FFmpeg đã được đóng gói sẵn." },
  { title: "Đăng nhập", copy: "Dùng tài khoản hiện tại để đồng bộ gói cước, credit và lịch sử video." },
  { title: "Duyệt và xuất MP4", copy: "Thêm nội dung, kết nối AI, chỉnh từng cảnh và lưu video trên máy bạn." },
];

export function DesktopToolPage({ requestedKind }: { requestedKind?: VideoKind }) {
  const { user } = useSession();
  return (
    <section className="page-stack">
      <PageHeader
        kicker="Ứng dụng Windows"
        title="Tạo video trên máy bạn"
        lede={requestedKind
          ? `Mở Desktop Tool để tạo video ${KIND_LABELS[requestedKind]}. Website dành cho giới thiệu, tài khoản và gói cước.`
          : "Tải Desktop Tool để tạo video. Website dành cho giới thiệu, tài khoản và gói cước."}
        actions={
          <a className="button" href={SITE_CONFIG.desktopDownloadUrl} rel="noopener noreferrer">
            Tải cho Windows (.zip)
          </a>
        }
      />
      <div className="quick-create-grid">
        {STEPS.map((item, index) => (
          <article className="panel" key={item.title}>
            <p className="kicker">Bước {index + 1}</p>
            <h2>{item.title}</h2>
            <p className="meta">{item.copy}</p>
          </article>
        ))}
      </div>
      <p className="meta">
        MP4 và ảnh dựng được lưu trên ổ đĩa của bạn.
        {user?.billing ? ` Tài khoản còn ${user.billing.credits_remaining} credit.` : ""}{" "}
        <a href={SITE_CONFIG.releasesUrl} target="_blank" rel="noopener noreferrer">Xem các bản phát hành</a>
      </p>
    </section>
  );
}
