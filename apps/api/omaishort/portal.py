"""Keep public deployments out of desktop processing, including upload parsing."""

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from omaishort import config

DESKTOP_ONLY_MESSAGE = (
    "Tạo và xử lý video chỉ chạy trên omaishort Desktop Tool. "
    "Vui lòng tải ứng dụng về máy và đăng nhập bằng tài khoản này."
)


class PortalPolicyMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and config.WEB_PORTAL_ONLY:
            path = scope["path"].rstrip("/")
            desktop_route = (
                any(path == prefix or path.startswith(prefix + "/") for prefix in ("/jobs", "/scripts", "/providers"))
                or path == "/templates/reverse"
            )
            if scope["method"] in {"POST", "PUT", "PATCH"} and desktop_route:
                response = JSONResponse({"detail": DESKTOP_ONLY_MESSAGE}, status_code=403)
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
