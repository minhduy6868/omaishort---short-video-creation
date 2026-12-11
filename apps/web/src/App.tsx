import { useEffect } from "react";
import { Shell } from "./Shell";
import { useNav } from "./nav";
import { SITE_CONFIG } from "./config/site";
import { AccountPage } from "./pages/AccountPage";
import { AdminPage } from "./pages/AdminPage";
import { ComposePage } from "./pages/ComposePage";
import { DesktopToolPage } from "./pages/DesktopToolPage";
import { Gate } from "./pages/Gate";
import { JobPage } from "./pages/JobPage";
import { SupportPage } from "./pages/SupportPage";
import { WorkPage } from "./pages/WorkPage";
import { useSession } from "./session";
import "./App.css";

function Redirect({ to }: { to: string }) {
  const { go } = useNav();
  useEffect(() => {
    go(to);
  }, [go, to]);
  return null;
}

export default function App() {
  const { route } = useNav();
  const { user, ready, offline, ensureSessionLoaded } = useSession();

  useEffect(() => {
    ensureSessionLoaded();
  }, [ensureSessionLoaded]);

  useEffect(() => {
    let meta = document.querySelector('meta[name="robots"]') as HTMLMetaElement | null;
    if (!meta) {
      meta = document.createElement("meta");
      meta.name = "robots";
      document.head.appendChild(meta);
    }
    meta.content = "noindex, nofollow";
  }, [route.name]);

  if (!ready) {
    return (
      <p className="boot">
        {offline ? "Chưa kết nối được API (cổng 8765), đang thử lại…" : "Đang mở studio…"}
      </p>
    );
  }

  const gate = route.name === "login" || route.name === "register";
  if (!user && !gate) return <Redirect to="/login" />;
  if (user && gate) return <Redirect to="/work" />;
  if (!user && route.name === "login") return <Gate mode="login" />;
  if (!user && route.name === "register") return <Gate mode="register" />;

  let page = <WorkPage />;
  if (route.name === "drama" || route.name === "news" || route.name === "knowledge") {
    page = SITE_CONFIG.isWebPortal ? (
      <DesktopToolPage requestedKind={route.name} />
    ) : (
      <ComposePage key={route.name} kind={route.name} />
    );
  }
  if (route.name === "download") page = <DesktopToolPage />;
  if (route.name === "account") page = <AccountPage />;
  if (route.name === "support") page = <SupportPage />;
  if (route.name === "admin") page = <AdminPage />;
  if (route.name === "watch") {
    page = SITE_CONFIG.isWebPortal ? <DesktopToolPage /> : <JobPage key={route.id} id={route.id} />;
  }

  return <Shell>{page}</Shell>;
}
