import { PageHeader } from "../components";
import { SITE_CONFIG } from "../config/site";
import { useNav } from "../nav";
import { useSession } from "../session";
import type { VideoKind } from "../types";

const KIND_LABELS: Record<VideoKind, string> = {
  drama: "Drama",
  news: "News",
  knowledge: "Kiến thức",
};

const STEPS = [
  {
    step: "01",
    title: "Tải & giải nén Desktop Tool",
    copy: "Tải gói omaishort-win-x64.zip cho Windows, giải nén và mở trực tiếp — đã đóng gói sẵn FFmpeg và môi trường chạy.",
  },
  {
    step: "02",
    title: "Đăng nhập bằng tài khoản web",
    copy: "Đăng nhập bằng đúng email đang dùng trên omaishort.ourvibe.tech. Gói cước, số dư credit và lịch sử video tự động đồng bộ.",
  },
  {
    step: "03",
    title: "Kết nối AI Hub & xuất MP4",
    copy: "Kết nối ChatGPT, Muse, Grok và ElevenLabs ngay trên máy để dựng video Drama, News, Kiến thức 1080×1920 và lưu MP4 cục bộ.",
  },
];

export function DesktopToolPage({ requestedKind }: { requestedKind?: VideoKind }) {
  const { go } = useNav();
  const { user } = useSession();

  const kindNote = requestedKind
    ? `Chức năng tạo video ${KIND_LABELS[requestedKind]} chỉ chạy trên bản Desktop Tool.`
    : "Trang web chỉ dùng để theo dõi thống kê, quản lý tài khoản và mua gói credit.";

  return (
    <section className="page-stack">
      <PageHeader
        kicker="Desktop Tool · Tạo video"
        title="Tải omaishort Desktop Tool để tạo video"
        lede={`${kindNote} Tải bản Desktop về máy Windows để kết nối AI Hub (ChatGPT, Muse, Grok, ElevenLabs) và dựng video MP4 1080×1920 trực tiếp.`}
        actions={
          <>
            <a className="button" href={SITE_CONFIG.desktopDownloadUrl} rel="noopener noreferrer">
              Tải cho Windows (.zip)
            </a>
            <button type="button" className="ghost" onClick={() => go("/account")}>
              Mua gói & Credit
            </button>
          </>
        }
      />

      <div className="credit-banner">
        <div>
          <strong>Đồng bộ tự động với tài khoản {user?.email || "của bạn"}</strong>
          <p className="meta">
            {user?.role === "operator"
              ? "Tài khoản quản trị (operator) — không giới hạn credit khi dựng video trên Desktop Tool."
              : user?.billing
                ? `Gói hiện tại: ${user.billing.status === "trial" ? "Trial" : user.billing.plan_code} · còn ${user.billing.credits_remaining} credit. Đăng nhập trên Tool là dùng được ngay.`
                : "Mua gói credit ngay trên web và đăng nhập trên Desktop Tool để bắt đầu tạo video."}
          </p>
        </div>
        <div className="hub-actions">
          <a className="button" href={SITE_CONFIG.desktopDownloadUrl} rel="noopener noreferrer">
            Tải bản mới nhất
          </a>
          <a className="button ghost" href={SITE_CONFIG.releasesUrl} target="_blank" rel="noopener noreferrer">
            Xem các bản phát hành
          </a>
        </div>
      </div>

      <div className="quick-create-grid">
        {STEPS.map((item) => (
          <div key={item.step} className="panel">
            <div className="quick-card-head">
              <span className="table-badge">Bước {item.step}</span>
            </div>
            <div className="quick-card-body">
              <strong>{item.title}</strong>
              <small>{item.copy}</small>
            </div>
          </div>
        ))}
      </div>

      <section className="panel">
        <div className="section-head compact">
          <div>
            <p className="kicker">Vì sao tạo video trên Desktop?</p>
            <h2>Trọn bộ sức mạnh chạy thẳng trên máy bạn</h2>
          </div>
          <div className="hub-actions">
            <button type="button" className="ghost" onClick={() => go("/work")}>
              Về trang Thống kê
            </button>
            <button type="button" className="ghost" onClick={() => go("/support")}>
              Cần hỗ trợ cài đặt?
            </button>
          </div>
        </div>
        <p className="meta">
          Desktop Tool cho phép bạn đăng nhập trực tiếp phiên trình duyệt ChatGPT, Muse, Grok và ElevenLabs trên máy cá nhân,
          render FFmpeg 1080×1920 tốc độ cao và lưu file MP4 thẳng vào ổ cứng của bạn. Toàn bộ thống kê, lịch sử video và
          số dư gói cước vẫn tự động đồng bộ về cổng web này.
        </p>
      </section>
    </section>
  );
}
