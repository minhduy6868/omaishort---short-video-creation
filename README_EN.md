<div align="center">

# omaishort

**Turn scripts, articles and topics into vertical videos with voiceover and karaoke captions.**

Drama · News · Knowledge · `1080 × 1920` · `30 fps`

[Website](https://omaishort.ourvibe.tech) · [Windows releases](https://github.com/minhduy6868/omaishort---short-video-creation/releases/latest) · [Tiếng Việt](README.md) · [License](COMMERCIAL-LICENSE.md)

[Demos](#demos) · [Video types](#video-types) · [Local setup](#local-setup) · [API example](#api-example) · [Deployment](#deployment)

</div>

omaishort takes content through **writing → storyboarding → stills and voiceover → scene review → MP4**. Use it for an original short story, an article-based news report, or an illustrated explanation of a topic or GitHub project.

The public website runs as an account, billing and download portal. EC2 entrypoints force `WEB_PORTAL_ONLY=1`, blocking video creation/rendering, reference analysis and AI Hub operations. Render videos in the local Desktop Tool. The portable Windows release includes Python, FFmpeg and the Studio UI.

## Demos

### Rendered videos

These two Knowledge samples were rendered by the project pipeline, with Vietnamese narration, word-level captions and Ken Burns motion. Demo files are **540 × 960 / 30 fps** previews; the engine targets **1080 × 1920 / 30 fps** output. Click a thumbnail to open the MP4.

<table>
  <tr>
    <td align="center" width="50%">
      <a href="docs/demo/knowledge-history.mp4">
        <img src="docs/demo/knowledge-history.jpg" width="240" alt="Vietnamese history short about Lý Thường Kiệt" />
      </a>
      <p><b>History · Lý Thường Kiệt</b> · ~97 seconds</p>
      <p>Topic → narration → archival imagery → vertical short.</p>
      <a href="docs/demo/knowledge-history.mp4">Open MP4</a>
    </td>
    <td align="center" width="50%">
      <a href="docs/demo/knowledge-skills.mp4">
        <img src="docs/demo/knowledge-skills.jpg" width="240" alt="Short introducing the mattpocock/skills GitHub project" />
      </a>
      <p><b>Tech / GitHub · mattpocock/skills</b> · ~106 seconds</p>
      <p>Repository README → explanation → vertical short.</p>
      <a href="docs/demo/knowledge-skills.mp4">Open MP4</a>
    </td>
  </tr>
</table>

> If GitHub opens a file page, choose **View raw / Download** to play or save it. The included MP4s are Knowledge samples. Drama and News are demonstrated with real UI screenshots, sample inputs and API payloads.

### Studio screenshots

Captured from the local application using a demo account and the **brutal** theme. The administrator can also select the **soft** theme. The screenshots show the Vietnamese UI.

![Knowledge Studio: topic input, render settings and references](docs/demo/studio-knowledge.png)

<details>
<summary>Show Drama and News screens</summary>

**Drama — scripts, characters and story shape**

![Drama creation screen](docs/demo/studio-drama.png)

**News — article content and editorial imagery**

![News creation screen](docs/demo/studio-news.png)

</details>

## Video types

| Type | Input | Visual treatment | Try it |
| --- | --- | --- | --- |
| **Drama · original story** | Your script, with `drama_shape=custom` | Character Bible references; I2V when available, Ken Burns fallback | [English confession](samples/confession-60s.md), [Vietnamese dialogue](samples/dialogue-60s.md) |
| **Drama · viral story shape** | An idea and characters, with `drama_shape=default` | Humiliation → reveal → karma, told in five beats | A hotel cleaner is mocked in the lobby; the guest discovers she founded the hotel. |
| **News** | Article URL or pasted report | Editorial/article images, presenter narration and Ken Burns | [News fixture](samples/brief-60s.md) for exercising the pipeline |
| **Knowledge · topic** | A topic or question | Written narration, beat-specific illustrations and Ken Burns | [Topic fixture](samples/knowledge-topic.md) |
| **Knowledge · GitHub** | A repository URL with a README | Project explanation with matching imagery and Ken Burns | `https://github.com/mattpocock/skills` |

Drama also supports `drama_shape=infer`. Legacy `kind=brief` maps to `news`.

**Reference video analysis** is an optional input: upload MP4/MOV/WebM/MKV, up to 120 MB, to extract shot timing, framing, camera moves and palette into a reusable `VIDEO.md` blueprint. Apply its structure to newly generated content and images.

### Studio workflow

1. Sign in and choose Drama, News or Knowledge.
2. Paste content/a URL, select a language, voice and target duration; optionally attach reference images or a logo.
3. Use a script preset, retention scoring (`0–100`), AI rewriting or a caption preset as needed.
4. Create the job. By default it pauses after stills and voiceover so you can edit individual scenes.
5. Choose **Xuất MP4** to continue captions and rendering, then download from `/watch/{id}`.

Each scene has **one primary still** and **1–3 shots** sharing its `still_id`. Final duration follows the actual narration. I2V is Drama-only; News and Knowledge use Ken Burns. `render/motion.json` records the actual mode: `kenburns`, `i2v` or `mixed`.

## Included features

- Scene editing, image regeneration/replacement, Character Bible references, voiceover, ASS karaoke captions and background music ducking.
- Email/password and JWT authentication, optional Google OAuth, creator/operator roles and an admin console.
- Default creator trial: **5 credits / 14 days**. One HTTP job holds one credit; a failed job refunds it. Default referral bonuses: `+2` to the inviter, `+1` to the new account.
- Bank transfer/VietQR, optional SePay webhook confirmation, PayPal and USDT BEP20 checkout. PayPal/USDT currently require operator approval.
- Support tickets, optional SMTP, local video storage and artifact cleanup.

Plan values are configurable. See [billing rules](docs/BILLING.md) and [authentication](docs/AUTH.md).

## Local setup

### Windows Portable

Download `omaishort-win-x64.zip` from [Releases](https://github.com/minhduy6868/omaishort---short-video-creation/releases/latest), extract it and open **`Omaishort.bat`**. See [HANDOVER.md](docs/HANDOVER.md) for cloud-connected releases and account synchronization.

### From source

Prerequisites: **Python 3.11+**, **Node.js 22** (matching CI) and npm. Rendering needs FFmpeg with ASS/libass support; the engine uses FFmpeg on `PATH` or the `imageio-ffmpeg` binary. Remote providers need Internet access and the corresponding account/keys.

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

Set an **absolute** SQLite path in `.env`, matching your clone location:

```dotenv
DATABASE_URL=sqlite:///D:/projects/omaishort/data/omaishort.db
API_HOST=127.0.0.1
API_PORT=8765
```

Terminal 1:

```powershell
cd apps/api
.\.venv\Scripts\python.exe run.py
```

Terminal 2, starting at the repository root:

```powershell
cd apps/web
npm ci
npm run dev
```

</details>

<details>
<summary><b>Linux / Bash</b></summary>

From the repository root, with `python3-venv` installed:

```bash
cp .env.example .env
python3 -m venv apps/api/.venv
apps/api/.venv/bin/python -m pip install -r apps/api/requirements.txt -r apps/api/requirements-dev.txt
apps/api/.venv/bin/python -m playwright install --with-deps chromium
```

Set the absolute database path in `.env`, for example:

```dotenv
DATABASE_URL=sqlite:////home/you/omaishort/data/omaishort.db
API_HOST=127.0.0.1
API_PORT=8765
```

Terminal 1: `cd apps/api`, then `.venv/bin/python run.py`.

Terminal 2, from the repository root: `cd apps/web`, then `npm ci` and `npm run dev`.

</details>

Open [Studio](http://127.0.0.1:5173/work), the [landing page](http://127.0.0.1:5173/en) or [Swagger](http://127.0.0.1:8765/docs). The first account in a fresh local database becomes `operator`; later accounts become creators with a trial.

> Choose a database explicitly. Without SQLite, D1 or cloud mode, the backend defaults to PostgreSQL on `127.0.0.1:5432`. PostgreSQL initialization is in [scripts/init_postgres.sql](scripts/init_postgres.sql). The local Vite server proxies API routes to port `8765`.

### Providers

The configuration reference is [`.env.example`](.env.example). Check `/providers` or the local Account screen for adapter status.

| Task | Integrated options | Main settings |
| --- | --- | --- |
| Writing | ChatGPT Web for Knowledge; OpenAI-compatible HTTP/Ollama; source fallback | `CHATGPT_WEB_ENABLED`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL` |
| Stills | Pollinations, Gemini, xAI, OpenAI; editorial source images where available | `POLLINATIONS_*`, `GEMINI_API_KEY`, `XAI_API_KEY`, `OPENAI_API_KEY` |
| Voice | ElevenLabs, Edge-TTS | `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` |
| Drama I2V | Muse/Grok Hub, xAI HTTP, HF Spaces, WaveSpeed, Pollinations; Ken Burns fallback | Provider keys/token and Hub sign-in |
| Reference analysis | HTTP VLM, Gemini/OpenAI Vision; FFmpeg/Pillow fallback | `REA_VLM_*`, `GEMINI_API_KEY`, `OPENAI_API_KEY` |

Availability and charges depend on the provider. Jobs requiring photographic stills can fail if no provider supplies a valid image. Ken Burns moves the camera over a still image.

## API example

Create an account in the local Studio first. This Python example logs in and creates a Knowledge job with automatic rendering enabled:

```python
import getpass
import time
from pathlib import Path

import httpx

with httpx.Client(base_url="http://127.0.0.1:8765", timeout=60) as client:
    response = client.post("/auth/login", json={
        "email": input("Studio email: "),
        "password": getpass.getpass("Password: "),
    })
    response.raise_for_status()
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    response = client.post("/jobs", json={
        "kind": "knowledge",
        "mode": "script",
        "text": "Explain why the sky is blue, using a simple everyday example.",
        "language": "en",
        "target_seconds": 60,
        "mix": {"pause_before_render": False},
    })
    response.raise_for_status()
    job_id = response.json()["id"]
    while True:
        response = client.get(f"/jobs/{job_id}")
        response.raise_for_status()
        job = response.json()
        print(job["status"], job["stage"])
        if job["status"] in {"done", "failed", "paused"}:
            break
        time.sleep(2)
    if job["status"] == "done":
        response = client.get(f"/jobs/{job_id}/download")
        response.raise_for_status()
        Path("demo-knowledge.mp4").write_bytes(response.content)
    else:
        print(job.get("error") or f"Review the job at /watch/{job_id}")
```

Run with the API virtual environment, which includes `httpx`. More payloads for **Drama, News and GitHub**, plus a PowerShell example, are in the [Vietnamese API guide](README.md#api). Full authenticated endpoints are available at `/docs`.

From `apps/api`, inspect CLI flags or analyze a reference video:

```powershell
.\.venv\Scripts\python.exe -m omaishort --help
.\.venv\Scripts\python.exe -m omaishort --reverse 'D:\videos\reference.mp4' --language en
```

On Linux use `.venv/bin/python`. The current CLI inherits the default review pause; the API examples explicitly set `mix.pause_before_render=false` for unattended MP4 output.

## Pipeline and storage

```mermaid
flowchart LR
  Input["Script / Article / Topic / GitHub"] --> A[Analyze]
  A --> P[Plan]
  P --> R[Refs]
  R --> S[Stills]
  S --> T[TTS]
  T --> Review[Scene review]
  Review --> C[Captions]
  C --> Render["Render: I2V / Ken Burns"]
  Render --> MP4["1080 × 1920 MP4"]
```

Knowledge topics/GitHub inputs add `script.json` before Analyze. Internal beat keys are `hook → conflict → rising_action → twist → ending`, interpreted as news progression or an explanatory argument for editorial videos. TTS determines the final timing.

SQLite, PostgreSQL or Cloudflare D1 store account/job metadata. The rendering machine stores stills, audio, captions and MP4s in `data/jobs/<id>/`. Cloudflare Pages/Workers do not run FFmpeg. Remotion reads `timeline.json` for preview; FFmpeg remains the main renderer.

## Deployment

| Model | Setup |
| --- | --- |
| Local / Desktop | SQLite, or `CLOUD_API_URL` for cloud accounts |
| Cloudflare + Desktop | Pages portal + Worker/D1 + portable renderer; [handover guide](docs/HANDOVER.md) |
| EC2 + separate frontend | HTTPS account API with `WEB_PORTAL_ONLY=1`; frontend `VITE_API_BASE_URL`; no video processing |
| EC2, same origin | Build `apps/web/dist`, set backend `SERVE_WEB_DIST=1`; video processing remains disabled |

For Docker, create and configure `.env` at the repository root, then run:

```bash
cp .env.example .env
docker compose -f deploy/ec2/docker-compose.yml up -d --build
curl http://127.0.0.1:8765/health
```

Compose defaults to container SQLite and persists artifacts to the host `data/` directory. See [EC2 scripts](deploy/ec2/) for systemd, Nginx and shared-host deployment.

For separate origins, configure `PUBLIC_WEB_ORIGIN`, `CORS_ORIGINS` and `VITE_API_BASE_URL`. Cross-site HTTPS cookies use `AUTH_COOKIE_SECURE=1`, `AUTH_COOKIE_SAMESITE=none`; HTTPS frontends also need an HTTPS API. The [Pages workflow](.github/workflows/cd-pages.yml) builds in **portal mode**. Public hostnames always show the portal, including builds with an accidental `VITE_WEB_PORTAL_ONLY=0` setting.

Build a Windows bundle from PowerShell at the repository root:

```powershell
.\scripts\build_portable_windows.ps1
# Optional cloud accounts:
.\scripts\build_portable_windows.ps1 -CloudApiUrl 'https://your-worker.workers.dev'
```

Output: `dist/omaishort-win-x64.zip`. With the development environment and web build ready, launch the desktop window using `.\apps\desktop\omaishort.ps1`.

## Verification and troubleshooting

From the repository root on Windows:

```powershell
.\apps\api\.venv\Scripts\python.exe -m pytest -q
node --test apps/cloud/test_worker.mjs
cd apps/web
npm run build
```

Linux: use `apps/api/.venv/bin/python -m pytest -q`. Web builds include TypeScript checking; run `npx tsc --noEmit` separately if needed.

| Symptom | Check |
| --- | --- |
| Database connection fails | Set `DATABASE_URL` explicitly; SQLite is not the default in every mode |
| Studio is waiting for the API | Check `/health`, the backend process and the Vite proxy target |
| Job is `paused:review` | Review stills/voiceover and choose Export MP4 |
| Drama only pans/zooms | Check `render/motion.json` and I2V provider credentials/status |
| Still generation fails | Inspect the job error, `/providers`, quota and image references |
| Job creation returns `402` | Check credits and subscription expiry |
| MP4 is unavailable on another machine | Cloud metadata sync does not upload the locally stored MP4 |

## Project map and documentation

| Path | Purpose |
| --- | --- |
| [apps/api](apps/api/) | FastAPI, pipeline, providers and account services |
| [apps/web](apps/web/) | React/Vite Studio, portal and landing pages |
| [apps/cloud](apps/cloud/) | Worker REST/JWT API and D1 |
| [apps/desktop](apps/desktop/) | Windows launcher |
| [apps/remotion](apps/remotion/) | Timeline preview |
| [packages/schema](packages/schema/) | Shared models and contracts |
| [prompts](prompts/), [samples](samples/) | System prompts and sample inputs |
| [tests](tests/), [scripts](scripts/) | Tests, packaging and deployment tools |

[Requirements](docs/REQUIREMENTS.md) · [Research](docs/RESEARCH.md) · [Roadmap](docs/ROADMAP.md) · [Auth](docs/AUTH.md) · [Billing](docs/BILLING.md) · [Handover](docs/HANDOVER.md) · [Agent rules](AGENTS.md)

## License

Personal evaluation, commercial deployment, white-label terms and contact information are in [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
