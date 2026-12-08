import { FormEvent, useEffect, useState } from "react";
import {
  forgotPassword,
  googleAuthStatus,
  linkGoogleAccount,
  login,
  register,
  resetPassword,
  startGoogleLogin,
} from "../api";
import { useNav } from "../nav";
import { useSession } from "../session";

export function Gate({ mode }: { mode: "login" | "register" }) {
  const { go } = useNav();
  const { setUser } = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [googleOn, setGoogleOn] = useState(false);
  const [resetToken, setResetToken] = useState<string | null>(null);
  const [forgotMode, setForgotMode] = useState(false);
  const registering = mode === "register";

  useEffect(() => {
    void googleAuthStatus().then((s) => setGoogleOn(s.enabled));
    const params = new URLSearchParams(window.location.search);
    const oauthError = params.get("oauth_error");
    const token = params.get("reset_token");
    if (oauthError === "email_exists_link_required") {
      setMessage(
        "Email Google đã có tài khoản mật khẩu. Đăng nhập bằng mật khẩu rồi hệ thống sẽ hỏi liên kết Google.",
      );
    } else if (oauthError) {
      setMessage(`Google: ${oauthError}`);
    }
    if (token) {
      setResetToken(token);
      setForgotMode(false);
    }
    const ref = params.get("ref");
    if (ref) {
      try {
        window.localStorage.setItem("omaishort_invite", ref.trim().toUpperCase());
      } catch {
        /* ignore */
      }
    }
  }, []);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setMessage(null);
    try {
      if (resetToken) {
        const me = await resetPassword(resetToken, password);
        setUser(me);
        go("/work");
        return;
      }
      if (forgotMode) {
        await forgotPassword(email);
        setMessage("Nếu email tồn tại, chúng tôi đã gửi liên kết đặt lại mật khẩu.");
        setForgotMode(false);
        return;
      }
      const invite = (() => {
        try {
          return window.localStorage.getItem("omaishort_invite");
        } catch {
          return null;
        }
      })();
      const me = registering
        ? await register(email, password, name.trim() || undefined, invite)
        : await login(email, password);
      if (registering) {
        try {
          window.localStorage.removeItem("omaishort_invite");
        } catch {
          /* ignore */
        }
      }
      setUser(me);
      const params = new URLSearchParams(window.location.search);
      if (params.get("oauth_error") === "email_exists_link_required") {
        try {
          const linked = await linkGoogleAccount();
          if (linked.user) setUser(linked.user);
          setMessage(linked.linked ? "Đã liên kết Google." : null);
        } catch {
          /* optional */
        }
      }
      go("/work");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Auth failed");
    }
  }

  return (
    <main className="gate">
      <div className="gate-top">
        <p className="kicker">omaishort</p>
        <a href="/vi" className="gate-home-link">
          ← Landing Page
        </a>
      </div>
      <h1>
        {resetToken ? "Đặt lại mật khẩu" : forgotMode ? "Quên mật khẩu" : registering ? "Đăng ký" : "Đăng nhập"}
      </h1>
      <p className="lede">
        {resetToken
          ? "Nhập mật khẩu mới (tối thiểu 8 ký tự)."
          : forgotMode
            ? "Nhập email tài khoản. Chúng tôi không tiết lộ email có tồn tại hay không."
            : "Tài khoản giữ job và file của bạn. Video vẫn render trên máy này."}
      </p>
      <form className="panel narrow" onSubmit={(event) => void onSubmit(event)}>
        {registering && !forgotMode && !resetToken ? (
          <label>
            Tên
            <input value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
          </label>
        ) : null}
        {!resetToken ? (
          <label>
            Email
            <input
              type="email"
              autoComplete="username"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
        ) : null}
        {!forgotMode ? (
          <label>
            Mật khẩu
            <input
              type="password"
              autoComplete={registering || resetToken ? "new-password" : "current-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              required
            />
          </label>
        ) : null}
        {message ? <p className="err">{message}</p> : null}
        <div className="actions">
          <button type="submit">
            {resetToken
              ? "Lưu mật khẩu mới"
              : forgotMode
                ? "Gửi liên kết"
                : registering
                  ? "Tạo tài khoản"
                  : "Vào studio"}
          </button>
          {!registering && !resetToken ? (
            <button
              type="button"
              className="ghost"
              onClick={() => {
                setForgotMode((v) => !v);
                setMessage(null);
              }}
            >
              {forgotMode ? "Quay lại đăng nhập" : "Quên mật khẩu?"}
            </button>
          ) : null}
          {!forgotMode && !resetToken ? (
            <button
              type="button"
              className="ghost"
              onClick={() => go(registering ? "/login" : "/register")}
            >
              {registering ? "Đã có tài khoản? Đăng nhập" : "Chưa có tài khoản? Đăng ký"}
            </button>
          ) : null}
        </div>
        {googleOn && !forgotMode && !resetToken ? (
          <div className="actions" style={{ marginTop: 12 }}>
            <button
              type="button"
              className="ghost"
              onClick={() => {
                void startGoogleLogin(
                  (() => {
                    try {
                      return window.localStorage.getItem("omaishort_invite");
                    } catch {
                      return null;
                    }
                  })(),
                )
                  .then((data) => {
                    window.location.href = data.authorize_url;
                  })
                  .catch((err) => setMessage(err instanceof Error ? err.message : "Google lỗi"));
              }}
            >
              Đăng nhập với Google
            </button>
            <p className="meta">Đăng nhập tài khoản Studio bằng Google — khác với hub ChatGPT/Grok trên trang Tài khoản.</p>
          </div>
        ) : null}
      </form>
    </main>
  );
}
