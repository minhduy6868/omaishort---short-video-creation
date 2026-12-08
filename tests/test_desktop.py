from pathlib import Path

from fastapi import FastAPI
from omaishort.d1 import D1Result
from fastapi.testclient import TestClient

from omaishort.desktop import attach_studio, find_app_browser


def test_attach_studio_serves_index_and_keeps_api(tmp_path: Path) -> None:
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "index.html").write_text("<h1>omaishort</h1>", encoding="utf-8")
    app = FastAPI()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    attach_studio(app, tmp_path)
    client = TestClient(app)
    page = client.get("/")
    asset = client.get("/assets/app.js")
    health_res = client.get("/health")
    assert page.status_code == 200
    assert "omaishort" in page.text
    assert asset.status_code == 200
    assert health_res.json()["status"] == "ok"
    for path in ("/login", "/drama", "/knowledge", "/watch/job123", "/en", "/vi", "/en/studio"):
        screen = client.get(path)
        assert screen.status_code == 200
        assert "omaishort" in screen.text


def test_desktop_window_opens_the_studio_not_the_landing(monkeypatch) -> None:
    import threading

    import uvicorn

    from omaishort import desktop

    opened: list[str] = []

    class InlineThread:
        def __init__(self, target, **_kwargs) -> None:
            self._target = target

        def start(self) -> None:
            self._target()

    monkeypatch.setattr(desktop, "attach_studio", lambda *_args: None)
    monkeypatch.setattr(desktop, "pick_desktop_port", lambda _h, p: (p, False))
    monkeypatch.setattr(desktop, "_wait_until_up", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(desktop, "open_studio_window", opened.append)
    monkeypatch.setattr(threading, "Thread", InlineThread)
    monkeypatch.setattr(uvicorn, "run", lambda *_args, **_kwargs: None)

    desktop.run()

    assert len(opened) == 1
    assert opened[0].endswith("/work"), "/ redirects to the /vi landing since fix/remake-ui"


def test_desktop_serves_public_demo_and_font_license(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text("<h1>Studio</h1>", encoding="utf-8")
    for folder, filename, body in (
        ("demo", "knowledge-history.mp4", b"demo-video"),
        ("assets", "vietnamese.woff2", b"wOF2"),
        ("font-licenses", "OFL.txt", b"SIL Open Font License"),
    ):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / filename).write_bytes(body)
    application = FastAPI()
    attach_studio(application, tmp_path)
    with TestClient(application) as client:
        assert client.get("/demo/knowledge-history.mp4").content == b"demo-video"
        assert client.get("/assets/vietnamese.woff2").content == b"wOF2"
        assert client.get("/font-licenses/OFL.txt").status_code == 200
        assert client.get("/download").status_code == 200
        assert client.get("/demo/../.env").status_code == 404


def test_portable_mode_defaults_to_local_sqlite_and_generates_env(tmp_path: Path, monkeypatch) -> None:
    import omaishort.config as cfg
    from omaishort import db, desktop

    env_file = tmp_path / ".env"
    data_dir = tmp_path / "data"
    created = desktop.ensure_portable_env(env_file, data_dir)
    assert created.is_file()
    body = created.read_text(encoding="utf-8")
    assert "AUTH_SECRET=" in body
    assert "DATABASE_URL=sqlite:///" in body
    assert "D1_WORKER_KEY" not in body

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("OMAISHORT_PORTABLE", "1")
    monkeypatch.setattr(cfg, "DATABASE_URL", "")
    monkeypatch.setattr(cfg, "D1_WORKER_URL", "")
    monkeypatch.setattr(cfg, "D1_WORKER_KEY", "")
    monkeypatch.setattr(cfg, "DATA_DIR", data_dir)
    monkeypatch.setattr(cfg, "PORTABLE_MODE", True)

    assert db.database_url().startswith("sqlite:///")
    assert not db.is_postgres()
    assert not db.is_d1()


def test_d1_result_reads_rows() -> None:
    result = D1Result([{"n": 2}, {"n": 3}])
    assert result.fetchone() == {"n": 2}
    assert result.fetchall() == [{"n": 3}]


def test_sqlite_url_skips_cloud_database(monkeypatch) -> None:
    import omaishort.config as cfg
    from omaishort import db

    monkeypatch.setenv("DATABASE_URL", "sqlite:///C:/tmp/omaishort-test.db")
    monkeypatch.setattr(cfg, "D1_WORKER_URL", "https://omaishort-db.example.workers.dev")
    monkeypatch.setattr(cfg, "D1_WORKER_KEY", "test-key")
    assert db.database_url().startswith("sqlite")
    assert not db.is_d1()


def test_find_app_browser_is_optional() -> None:
    found = find_app_browser()
    assert found is None or Path(found[0]).exists()
