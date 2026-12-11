"""Tests for EC2 cross-origin API wiring: dynamic CORS, cookie SameSite safety, and ?token= media auth."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from omaishort import auth, config, db


def test_cors_origins_list_merges_public_origin_and_csv(monkeypatch) -> None:
    monkeypatch.setattr(config, "PUBLIC_WEB_ORIGIN", "https://omaishort.ourvibe.tech/")
    monkeypatch.setenv("CORS_ORIGINS", "https://omaishort.pages.dev/, https://api.omaishort.ourvibe.tech")
    origins = config.cors_origins_list()
    assert "http://127.0.0.1:5173" in origins
    assert "http://localhost:5173" in origins
    assert "https://omaishort.ourvibe.tech" in origins
    assert "https://omaishort.pages.dev" in origins
    assert "https://api.omaishort.ourvibe.tech" in origins
    assert len(origins) == len(set(origins))


def test_cookie_samesite_requires_secure_for_none(monkeypatch) -> None:
    monkeypatch.setattr(auth, "AUTH_COOKIE_SAMESITE", "none")
    monkeypatch.setattr(auth, "AUTH_COOKIE_SECURE", False)
    assert auth._cookie_samesite() == "lax"

    monkeypatch.setattr(auth, "AUTH_COOKIE_SECURE", True)
    assert auth._cookie_samesite() == "none"


def test_media_endpoints_accept_query_token_for_cross_origin_ec2(tmp_path: Path, monkeypatch) -> None:
    db_url = f"sqlite:///{(tmp_path / 'omaishort.db').as_posix()}"
    monkeypatch.setenv("AUTH_SECRET", "ec2-media-test-secret-key-at-least-32")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(config, "DATABASE_URL", db_url)
    monkeypatch.setattr(config, "CLOUD_API_URL", "")
    monkeypatch.setattr(config, "D1_WORKER_URL", "")
    monkeypatch.setattr(config, "D1_WORKER_KEY", "")
    db.init_db()

    from omaishort.main import app

    with TestClient(app) as client:
        reg = client.post("/auth/register", json={"email": "ec2@test.com", "password": "password123"})
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        uid = reg.json()["user"]["id"]

        # Create a sample file under DATA_DIR/templates/<uid>/tpl_demo/frame.jpg
        frame = tmp_path / "data" / "templates" / uid / "tpl_demo" / "frame.jpg"
        frame.parent.mkdir(parents=True, exist_ok=True)
        frame.write_bytes(b"\xff\xd8\xff\xe0fake-jpeg-bytes")

        # Fresh client without cookies or Authorization header -> 401
        anon = TestClient(app)
        assert anon.get(f"/files/templates/{uid}/tpl_demo/frame.jpg").status_code == 401
        assert anon.get(f"/files/templates/{uid}/tpl_demo/frame.jpg?token=invalid").status_code == 401

        # With ?token=<access_token> -> 200 OK
        ok = anon.get(f"/files/templates/{uid}/tpl_demo/frame.jpg?token={token}")
        assert ok.status_code == 200
        assert ok.content.startswith(b"\xff\xd8\xff")


def test_web_portal_only_blocks_job_creation_but_allows_stats_and_billing(tmp_path: Path, monkeypatch) -> None:
    db_url = f"sqlite:///{(tmp_path / 'portal.db').as_posix()}"
    monkeypatch.setenv("AUTH_SECRET", "web-portal-test-secret-key-at-least-32")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(config, "DATABASE_URL", db_url)
    monkeypatch.setattr(config, "CLOUD_API_URL", "")
    monkeypatch.setattr(config, "D1_WORKER_URL", "")
    monkeypatch.setattr(config, "D1_WORKER_KEY", "")
    monkeypatch.setattr(config, "WEB_PORTAL_ONLY", True)
    db.init_db()

    from omaishort.main import app

    with TestClient(app) as client:
        h = client.get("/health")
        assert h.status_code == 200
        assert h.json()["mode"] == "portal"
        assert h.json()["can_create_video"] is False

        reg = client.post("/auth/register", json={"email": "portal@test.com", "password": "password123"})
        assert reg.status_code == 201
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # Stats & billing still work
        assert client.get("/jobs", headers=headers).status_code == 200
        assert client.get("/billing/me", headers=headers).status_code == 200
        assert client.get("/billing/plans").status_code == 200

        # Creating a video job on the web portal is blocked with 403 + Desktop Tool guidance
        created = client.post(
            "/jobs",
            headers=headers,
            json={"kind": "drama", "text": "Một câu chuyện ngắn test portal mode.", "language": "vi", "target_seconds": 15},
        )
        assert created.status_code == 403
        assert "Desktop Tool" in created.json()["detail"]

        # Security headers & SEO endpoints
        assert h.headers.get("x-content-type-options") == "nosniff"
        assert h.headers.get("x-frame-options") == "DENY"
        assert h.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
        rob = client.get("/robots.txt")
        assert rob.status_code == 200
        assert "Disallow: /login" in rob.text
        assert "Sitemap: https://omaishort.ourvibe.tech/sitemap.xml" in rob.text
        sm = client.get("/sitemap.xml")
        assert sm.status_code == 200
        assert 'hreflang="x-default"' in sm.text
        assert "https://omaishort.ourvibe.tech/en/privacy" in sm.text

