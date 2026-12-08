import { StrictMode, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import App from "./App";
import { SUPPORTED_LANGS, type SupportedLang } from "./i18n";
import "./i18n";
import "./styles/fonts.css";
import "./index.css";
import "./App.css";
import "./styles/theme.css";
import "./styles/skins.css";
import { useNav, NavProvider } from "./nav";
import { LandingPage } from "./pages/LandingPage";
import { PolicyPage, type PolicySection } from "./pages/PolicyPage";
import { SessionProvider } from "./session";
import { initTheme } from "./theme";
import "./styles/compact.css";

initTheme();
const STUDIO_PATHS = ["/login", "/register", "/work", "/drama", "/news", "/knowledge", "/account", "/download", "/support", "/admin"];

function NavSync() {
  const location = useLocation();
  const { go } = useNav();
  useEffect(() => {
    go(`${location.pathname}${location.search}`);
  }, [go, location.pathname, location.search]);
  return null;
}

function LandingRoute() {
  const { lang } = useParams();
  if (!lang || !SUPPORTED_LANGS.includes(lang as SupportedLang)) {
    return <Navigate to="/work" replace />;
  }
  return <LandingPage />;
}

function PolicyRoute({ section }: { section: PolicySection }) {
  const { lang } = useParams();
  if (!lang || !SUPPORTED_LANGS.includes(lang as SupportedLang)) {
    return <Navigate to={`/vi/${section}`} replace />;
  }
  return <PolicyPage section={section} />;
}

function AppRouter() {
  return (
    <BrowserRouter>
      <NavSync />
      <Routes>
        <Route path="/" element={<Navigate to="/vi" replace />} />
        {STUDIO_PATHS.map((path) => (
          <Route key={path} path={path} element={<App />} />
        ))}
        <Route path="/watch/:id" element={<App />} />
        <Route path="/privacy" element={<Navigate to="/vi/privacy" replace />} />
        <Route path="/policy" element={<Navigate to="/vi/privacy" replace />} />
        <Route path="/terms" element={<Navigate to="/vi/terms" replace />} />
        <Route path="/cookies" element={<Navigate to="/vi/cookies" replace />} />
        <Route path="/:lang/privacy" element={<PolicyRoute section="privacy" />} />
        <Route path="/:lang/terms" element={<PolicyRoute section="terms" />} />
        <Route path="/:lang/cookies" element={<PolicyRoute section="cookies" />} />
        <Route path="/:lang/studio" element={<Navigate to="/work" replace />} />
        <Route path="/:lang" element={<LandingRoute />} />
        <Route path="*" element={<Navigate to="/vi" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <NavProvider>
      <SessionProvider>
        <AppRouter />
      </SessionProvider>
    </NavProvider>
  </StrictMode>,
);
