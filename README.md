<div align="center">

# omaishort

**Turn scripts, news articles, topics, or GitHub repos into vertical short videos with AI voiceover and karaoke captions.**

Drama · News · Knowledge · `1080 × 1920` · `30 fps`

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](apps/api/requirements.txt)
[![React](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)](apps/web/package.json)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](apps/api/omaishort/main.py)
[![CI](https://github.com/minhduy6868/omaishort---short-video-creation/actions/workflows/ci.yml/badge.svg)](https://github.com/minhduy6868/omaishort---short-video-creation/actions/workflows/ci.yml)

[Website](https://omaishort.ourvibe.tech) · [Download Windows](https://github.com/minhduy6868/omaishort---short-video-creation/releases/latest) · [Tiếng Việt](README_VI.md) · [License](COMMERCIAL-LICENSE.md)

[Demos](#demos) · [Video Types](#video-types) · [Local Setup](#local-setup) · [API & CLI](#api) · [Deployment](#deployment) · [Security](#security) · [Docs](#docs)

</div>

**omaishort** is a local-first AI short-video studio built around a structured production pipeline: **script → storyboard → stills & voiceover → scene review → MP4**. Turn an original story into a 5-beat vertical drama, convert a news article into an editorial brief, or explain a topic or GitHub repository with narration and matching visuals.

**Web Portal vs. Desktop Tool:** The public website ([omaishort.ourvibe.tech](https://omaishort.ourvibe.tech)) and EC2 API (`WEB_PORTAL_ONLY=1`) serve as the **SaaS portal** for product overview, user statistics, account management, billing/plan upgrades, support tickets, and Desktop Tool downloads. All video creation, AI Hub browser sessions, reference video analysis, and FFmpeg rendering run locally inside the **Windows Desktop Tool** (or from source), with account balances and job metadata automatically synced via Cloudflare D1.

<a id="demos"></a>

## Demos

### Rendered Videos

Both Knowledge samples below were rendered end-to-end by the omaishort pipeline with Vietnamese narration, word-level ASS karaoke captions, and Ken Burns motion. Demo previews are encoded at **540 × 960 / 30 fps** for repository size; the engine renders full **1080 × 1920 / 30 fps** output. Click either thumbnail to open the MP4.

<table>
  <tr>
    <td align="center" width="50%">
      <a href="docs/demo/knowledge-history.mp4">
        <img src="docs/demo/knowledge-history.jpg" width="240" alt="Vietnamese history short about Lý Thường Kiệt with karaoke captions" />
      </a>
      <p><b>History · Lý Thường Kiệt</b> · ~97s</p>
      <p>Topic → narration → archival visuals → vertical short.</p>
      <a href="docs/demo/knowledge-history.mp4">Open MP4</a>
    </td>
    <td align="center" width="50%">
      <a href="docs/demo/knowledge-skills.mp4">
        <img src="docs/demo/knowledge-skills.jpg" width="240" alt="Vertical short explaining the mattpocock/skills GitHub repository" />
      </a>
      <p><b>Tech / GitHub · mattpocock/skills</b> · ~106s</p>
      <p>Repository README → explainer script → vertical short.</p>
      <a href="docs/demo/knowledge-skills.mp4">Open MP4</a>
    </td>
  </tr>
</table>

> If GitHub opens the blob view, select **View raw / Download** to play or save the file. Drama and News workflows are shown below with live Studio screenshots, sample fixtures, and API payloads.

### Studio Interface

Captured from the local Desktop Studio using a demo account and the **Brutal** theme (administrators can switch between **Brutal** and **Soft** site-wide).

![Knowledge Studio: topic input, render settings, and visual references](docs/demo/studio-knowledge.png)

<details>
<summary>View Drama and News Studio screens</summary>

**Drama — script, Character Bible, and story shape**

![Drama video creation screen](docs/demo/studio-drama.png)

**News — article URL/text and editorial imagery**

![News video creation screen](docs/demo/studio-news.png)

</details>

<a id="video-types"></a>

## Video Types & Sample Inputs

| Type | Input | Visuals & Motion | Try It |
| --- | --- | --- | --- |
| **Drama · Original Story** | Your own script (`drama_shape=custom`) | Character Bible locks face, wardrobe, location & props; I2V when available, Ken Burns fallback | [60s English confession](samples/confession-60s.md), [60s Vietnamese dialogue](samples/dialogue-60s.md) |
| **Drama · Viral Shape** | Idea & characters (`drama_shape=default`) | 5-beat arc: humiliation → escalation → reveal → karma | *"A hotel cleaner is mocked in the lobby. Nobody knows she owns the hotel."* |
| **News** | Article URL or pasted report | Editorial/article photography matched to beats; presenter voiceover + Ken Burns | [Sample news fixture](samples/brief-60s.md) |
| **Knowledge · Topic** | Any question or explainer topic | Structured narration, beat-matched illustrations + Ken Burns | [Sample topic fixture](samples/knowledge-topic.md) |
| **Knowledge · GitHub** | Repository URL with a README | README → explainer script, visuals + Ken Burns | `https://github.com/mattpocock/skills` |

Drama also supports `drama_shape=infer` to detect whether to preserve a custom script or expand an idea. Legacy `kind=brief` aliases cleanly to `news`.

**Reference Video Analysis (Reverse Blueprint):** Upload an MP4/MOV/WebM/MKV clip (up to 120 MB) to extract shot pacing, framing, camera movement, and color palette into a reusable `VIDEO.md` + `blueprint.json` template, then apply that pacing blueprint to newly generated scripts and visuals.

### Studio Workflow

1. Sign in to the Desktop Studio and choose **Drama**, **News**, or **Knowledge**.
2. Paste your script, topic, or URL; pick language, voice, and target duration; optionally attach character faces, props, editorial stills, or a logo.
3. Optionally apply a script preset, run the `0–100` retention audit, rewrite with AI, or select a caption style preset.
4. Create the job. By default, jobs pause at **Stills + Voiceover review** so you can inspect every scene, edit narration, regenerate a still, or upload a replacement image.
5. Click **Export MP4** to generate word-level ASS captions and render the final video, then preview and download from `/watch/{id}`.

Each scene uses **one primary still** shared across **1–3 camera shots** (`still_id`). Final video duration adapts to actual TTS audio length. Image-to-video (I2V) is Drama-only; actual motion mode is recorded in `render/motion.json` (`kenburns`, `i2v`, or `mixed`).

## What's Included

| Area | Capabilities |
| --- | --- |
| **Editing** | 5-beat script structure, scene storyboard, inline narration/still editing, still regeneration or manual upload, 9:16 live preview |
| **Visuals & Audio** | Character Bible identity consistency for Drama; editorial visuals for News/Knowledge; Edge-TTS & ElevenLabs voiceover; word-level ASS karaoke captions; auto-ducked background music |
| **References** | Character faces, locations, props, logos, and reusable `VIDEO.md` pacing blueprints from reference clips |
| **Accounts & Auth** | Email/password (`scrypt`), HS256 JWT + rotating refresh tokens, optional Google OAuth, `creator` and `operator` roles |
| **Plans & Referrals** | New creators start with **5 trial credits / 14 days**; each HTTP render holds 1 credit and refunds automatically on failure; referral links award `+2` credits to inviter and `+1` to invitee |
| **Checkout** | VietQR bank transfer, automatic SePay webhook confirmation, plus PayPal and USDT BEP20 (operator-approved) |
| **Operations** | Admin console, user support tickets with optional SMTP alerts, local MP4 storage library & artifact compaction |

All plan quotas and pricing are configurable by operators. See [docs/BILLING.md](docs/BILLING.md) and [docs/AUTH.md](docs/AUTH.md).

<a id="local-setup"></a>

## Local Setup

### Option 1 — Windows Portable (Recommended)

Download `omaishort-win-x64.zip` from [GitHub Releases](https://github.com/minhduy6868/omaishort---short-video-creation/releases/latest), extract it, and run **`Omaishort.bat`**. Python, FFmpeg, and the compiled Studio UI are bundled—no manual Python or Node installation required. See [docs/HANDOVER.md](docs/HANDOVER.md) for cloud-synced releases.

### Option 2 — Run From Source

Prerequisites: **Python 3.11+**, **Node.js 22**, npm, and FFmpeg with `libass` support (on `PATH` or via `imageio-ffmpeg`).

```bash
git clone https://github.com/minhduy6868/omaishort---short-video-creation.git
cd omaishort---short-video-creation
```

<details open>
<summary><b>Windows / PowerShell</b></summary>

From the repository root:

```powershell
Copy-Item .env.example .env
python -m venv apps/api/.venv
.\apps\api\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.txt -r apps/api/requirements-dev.txt
.\apps\api\.venv\Scripts\python.exe -m playwright install chromium
```

Set an **absolute** SQLite path in `.env`:

```dotenv
DATABASE_URL=sqlite:///D:/projects/omaishort/data/omaishort.db
API_HOST=127.0.0.1
API_PORT=8765
```

Terminal 1 (Backend API):

```powershell
cd apps/api
.\.venv\Scripts\python.exe run.py
```

Terminal 2 (Frontend Studio, from repo root):

```powershell
cd apps/web
npm ci
npm run dev
```

</details>

<details>
<summary><b>Linux / macOS (Bash)</b></summary>

From the repository root (install `python3-venv` on Ubuntu/Debian):

```bash
cp .env.example .env
python3 -m venv apps/api/.venv
apps/api/.venv/bin/python -m pip install -r apps/api/requirements.txt -r apps/api/requirements-dev.txt
apps/api/.venv/bin/python -m playwright install --with-deps chromium
```

Set an absolute SQLite path in `.env`:

```dotenv
DATABASE_URL=sqlite:////home/you/omaishort/data/omaishort.db
API_HOST=127.0.0.1
API_PORT=8765
```

Terminal 1: `cd apps/api && .venv/bin/python run.py`  
Terminal 2: `cd apps/web && npm ci && npm run dev`

</details>

Open [Local Studio](http://127.0.0.1:5173/work), the [English Landing Page](http://127.0.0.1:5173/en), or [Swagger API Docs](http://127.0.0.1:8765/docs). The first registered account on a fresh local database becomes `operator`; subsequent accounts receive `creator` trial access.

> If SQLite, D1, or cloud mode is not configured, the backend defaults to PostgreSQL at `127.0.0.1:5432` (see [scripts/init_postgres.sql](scripts/init_postgres.sql)). The local Vite server automatically proxies API requests to port `8765`.

### Provider Configuration

Copy [`.env.example`](.env.example) to `.env` and inspect live adapter readiness at `GET /providers` or on the local **Account** page.

| Stage | Built-in Adapters | Key Environment Variables |
| --- | --- | --- |
| **Writing / LLM** | ChatGPT Web Hub (Knowledge), OpenAI-compatible HTTP / Ollama, deterministic source fallback | `CHATGPT_WEB_ENABLED`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL` |
| **Still Generation** | Pollinations → Gemini → xAI → OpenAI; editorial source images for News/Knowledge | `POLLINATIONS_*`, `GEMINI_API_KEY`, `XAI_API_KEY`, `OPENAI_API_KEY` |
| **Voiceover (TTS)** | ElevenLabs (API or Hub) and Edge-TTS (`vi` / `en`) | `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` |
| **Drama I2V** | Muse / Grok Browser Hubs, xAI HTTP, Hugging Face Spaces, WaveSpeed, Pollinations; Ken Burns fallback | `XAI_API_KEY`, `HF_TOKEN`, `WAVESPEED_API_KEY`, `POLLINATIONS_KEY` |
| **Video Blueprint** | OpenAI-compatible VLM, Gemini/OpenAI Vision; FFmpeg + Pillow fallback | `REA_VLM_*`, `GEMINI_API_KEY`, `OPENAI_API_KEY` |

<a id="api"></a>

## API & CLI Examples

Create an account in the local Studio first, then run this Python example (using the API venv, which includes `httpx`) to create and download a Knowledge video with `pause_before_render=False`:

```python
import getpass
import time
from pathlib import Path

import httpx

with httpx.Client(base_url="http://127.0.0.1:8765", timeout=60) as client:
    res = client.post(
        "/auth/login",
        json={"email": input("Studio email: "), "password": getpass.getpass("Password: ")},
    )
    res.raise_for_status()
    client.headers["Authorization"] = f"Bearer {res.json()['access_token']}"

    res = client.post(
        "/jobs",
        json={
            "kind": "knowledge",
            "mode": "script",
            "text": "Explain why the sky is blue using a clear everyday analogy.",
            "language": "en",
            "target_seconds": 60,
            "mix": {"pause_before_render": False},
        },
    )
    res.raise_for_status()
    job_id = res.json()["id"]

    while True:
        job = client.get(f"/jobs/{job_id}").json()
        print(job["status"], job["stage"], job.get("progress", ""))
        if job["status"] in {"done", "failed", "paused"}:
            break
        time.sleep(2)

    if job["status"] == "done":
        dl = client.get(f"/jobs/{job_id}/download")
        dl.raise_for_status()
        Path("demo-knowledge.mp4").write_bytes(dl.content)
    else:
        print(job.get("error") or f"Review scene edits at /watch/{job_id}")
```

<details>
<summary>More payloads: Drama, News, and GitHub Knowledge</summary>

**Drama (viral story shape):**

```json
{
  "kind": "drama",
  "mode": "idea",
  "drama_shape": "default",
  "text": "A hotel cleaner is mocked by a wealthy guest in the lobby. Moments later, the CEO steps out and bows to her as the founder.",
  "language": "en",
  "target_seconds": 60,
  "mix": { "pause_before_render": false }
}
```

**News (editorial fixture):**

```json
{
  "kind": "news",
  "mode": "script",
  "text": "City libraries expand evening reading hours after a pilot week drew full attendance from students and remote workers. Three volunteer teams will now keep study halls open until 10 PM.",
  "language": "en",
  "target_seconds": 30,
  "mix": { "pause_before_render": false }
}
```

**Knowledge (GitHub README):**

```json
{
  "kind": "knowledge",
  "mode": "script",
  "text": "Introduce mattpocock/skills: what problem it solves, how developers use it, and who benefits most.",
  "source_url": "https://github.com/mattpocock/skills",
  "language": "en",
  "target_seconds": 90,
  "mix": { "pause_before_render": false }
}
```

</details>

### CLI & Reference Video Analysis

From `apps/api` (use `.venv/bin/python` on Linux/macOS):

```powershell
.\.venv\Scripts\python.exe -m omaishort --help
.\.venv\Scripts\python.exe -m omaishort --reverse 'D:\videos\reference.mp4' --language en
```

Full authenticated API routes (jobs, uploads, scene edits, billing, admin, support) are documented interactively at **`/docs`**.

## Pipeline & Storage

```mermaid
flowchart LR
  Input["Script / Article / Topic / GitHub"] --> Analyze["Analyze: 5-beat structure"]
  Analyze --> Plan["Plan: storyboard"]
  Plan --> Refs["Refs: Character Bible"]
  Refs --> Stills["Stills: 9:16 frames"]
  Stills --> TTS["TTS: voiceover timing"]
  TTS --> Review["Review: Stills + Audio"]
  Review --> Captions["Captions: ASS karaoke"]
  Captions --> Render["Render: I2V / Ken Burns + BGM"]
  Render --> MP4["1080 × 1920 / 30 fps MP4"]
```

```text
data/jobs/<job_id>/
├── bible.json
├── structure.json
├── storyboard.json
├── refs/
├── stills/
├── audio/voiceover.mp3
└── render/
    ├── captions.ass
    ├── motion.json
    └── short.mp4
```

Account and job metadata can live in SQLite, PostgreSQL, or Cloudflare D1. Heavy media artifacts (stills, audio, captions, MP4) stay on the rendering machine's local disk; Cloudflare Pages and Workers never run FFmpeg. `timeline.json` serves as the contract for Remotion previews while FFmpeg remains the primary renderer.

<a id="deployment"></a>

## Deployment & Packaging

| Topology | Best For | Key Settings |
| --- | --- | --- |
| **Local / Desktop** | Personal creation on Windows/Linux/macOS | SQLite or `CLOUD_API_URL` for synced accounts |
| **Cloudflare + Desktop** | Public web portal + centralized accounts + local render | Cloudflare Pages (`VITE_WEB_PORTAL_ONLY=1`) + Worker/D1 + Windows Portable ([HANDOVER.md](docs/HANDOVER.md)) |
| **EC2 API + Separate Frontend** | Hosted account/billing/stats API behind HTTPS | EC2 Docker/Caddy with `WEB_PORTAL_ONLY=1`, `CORS_ORIGINS`, `AUTH_COOKIE_SECURE=1`, `AUTH_COOKIE_SAMESITE=none`; frontend `VITE_API_BASE_URL` |
| **EC2 Same-Origin** | Single host serving portal & account API | Build `apps/web/dist` and set `SERVE_WEB_DIST=1` (`WEB_PORTAL_ONLY=1` stays enforced) |

### Docker on EC2 / Linux

```bash
cp .env.example .env
docker compose -f deploy/ec2/docker-compose.yml up -d --build
curl http://127.0.0.1:8765/health
```

Additional deployment assets live in [deploy/ec2/](deploy/ec2/) (`Dockerfile`, `setup_ec2.sh`, `nginx-omaishort.conf`, and `deploy_shared_docker.sh` for shared EC2 hosts). The GitHub Pages deployment workflow ([cd-pages.yml](.github/workflows/cd-pages.yml)) automatically builds the frontend in **Web Portal mode**.

### Build Windows Portable Bundle

```powershell
.\scripts\build_portable_windows.ps1
# Or bind to your cloud worker:
.\scripts\build_portable_windows.ps1 -CloudApiUrl 'https://your-worker.workers.dev'
```

Outputs `dist/omaishort-win-x64.zip`. If you already built the frontend locally, launch desktop mode directly with `.\apps\desktop\omaishort.ps1`.

<a id="security"></a>

## Security & SEO Posture

- **Authentication & Sessions:** Passwords hashed with `scrypt` (`n=2^14, r=8, p=1`) and verified via constant-time `hmac.compare_digest` with dummy-hash timing protection; HS256 access tokens with rotating refresh tokens; Google OAuth enforces CSRF `state` cookies and explicit password-confirmed account linking.
- **Public Portal Isolation:** EC2/public deployments enforce `WEB_PORTAL_ONLY=1` via middleware and route guards, returning `403` on video render, reference analysis, and local AI Hub endpoints while keeping stats, auth, billing, and support available.
- **Files, Webhooks & Headers:** `/files` strictly validates path canonicalization (`resolve().relative_to(DATA_DIR)`), blocks DB/secret files and local browser profile directories (`chatgpt-web`, `muse-web`, `grok-web`), and enforces per-user ownership. SePay webhooks verify HMAC-SHA256 signatures with a 5-minute replay window; Cloudflare Worker compares `APP_KEY` in constant time. Both Cloudflare Pages ([`_headers`](apps/web/public/_headers)) and FastAPI send `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy`.
- **SEO:** Multilingual landing & legal pages (`/vi`, `/en`, `/ja`) include static & dynamic OpenGraph/Twitter cards (`1200 × 630` `og-image.png`), JSON-LD (`WebSite`, `SoftwareApplication`, `WebPage`), reciprocal `hreflang` entries in [`sitemap.xml`](apps/web/public/sitemap.xml), and `noindex, nofollow` + `robots.txt` / `X-Robots-Tag` rules keeping authenticated portal routes out of search indexes.

## Verification & Troubleshooting

Run from the repository root (Windows PowerShell; on Linux/macOS replace `.venv/Scripts/python.exe` with `.venv/bin/python`):

```powershell
.\apps\api\.venv\Scripts\python.exe -m pytest -q
node --test apps/cloud/test_worker.mjs
cd apps/web
npm run build
```

| Symptom | What to Check |
| --- | --- |
| Database connection fails | Set `DATABASE_URL` explicitly; SQLite is not assumed when unset |
| Studio waits for API / `502` | Open `http://127.0.0.1:8765/health`, verify `run.py` and Vite proxy port |
| Job pauses at `paused:review` | Review stills and voiceover in `/watch/{id}`, then click **Export MP4** |
| Drama only uses Ken Burns | Inspect `render/motion.json` and I2V provider credentials / Hub sign-in |
| Still generation fails | Check job error, `GET /providers`, API keys, quota, and reference images |
| `POST /jobs` returns `402` | Check remaining credits and plan expiry on the **Account** page |
| `POST /jobs` returns `403` on web | Public web runs in Portal Mode (`WEB_PORTAL_ONLY=1`); render from the Desktop Tool |
| Metadata visible but MP4 missing on another PC | Cloudflare D1 syncs metadata; MP4 files stay on the local rendering machine |

<a id="docs"></a>

## Repository Map & Documentation

| Path | Purpose |
| --- | --- |
| [apps/api](apps/api/) | FastAPI backend, video pipeline, providers, auth, billing, support |
| [apps/web](apps/web/) | React/Vite Studio, Web Portal, and multilingual SEO landing pages |
| [apps/cloud](apps/cloud/) | Cloudflare Worker REST/JWT bridge and D1 schema |
| [apps/desktop](apps/desktop/) | Windows Desktop launcher |
| [apps/remotion](apps/remotion/) | Optional preview player consuming `timeline.json` |
| [packages/schema](packages/schema/) | Shared Pydantic models and storyboard/timeline contracts |
| [prompts](prompts/), [samples](samples/) | System prompts and sample story/news/topic fixtures |
| [tests](tests/), [scripts](scripts/) | Automated tests, Windows packager, and deployment helpers |

- [Product Requirements](docs/REQUIREMENTS.md) · [Research](docs/RESEARCH.md) · [Roadmap](docs/ROADMAP.md)
- [Authentication](docs/AUTH.md) · [Billing & Credits](docs/BILLING.md) · [Handover & Cloud Setup](docs/HANDOVER.md)
- [Agent Guidelines](AGENTS.md) · [Vietnamese README](README_VI.md)

## License

Personal evaluation, commercial deployment, white-label terms, and contact details are specified in [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
