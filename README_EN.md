<div align="center">

# OmaiShort — AI Short-Video SaaS Studio

**Turn scripts, news articles, topics, GitHub repositories, or reference videos into `1080×1920 @ 30fps` vertical short videos with AI voiceover, locked stills/I2V, word-level karaoke captions, and BGM sidechain ducking.**

[Tiếng Việt README](README.md) · [Live Demo (`omaishort.ourvibe.tech`)](https://omaishort.ourvibe.tech) · [Commercial License ($49)](https://payhip.com/b/WVYgo) · [Author Portfolio (`minhduy.tech`)](https://minhduy.tech)

</div>

---

## Overview

**OmaiShort** enforces a unified 5-beat retention contract (**`hook → conflict → rising_action → twist → ending`**) across every video:
- **`drama`**: Character Bible consistency (locked faces, outfits, props), Ken Burns or Image-to-Video (Muse / Grok / WaveSpeed / HuggingFace).
- **`news`**: Editorial article URL/summary ingestion with article & Wikimedia image collages + presenter narration.
- **`knowledge`**: Any topic, Wikipedia URL, or **GitHub repository README URL** turned into an illustrated explainer short.
- **Shot-by-Shot Reverse Engineering (`VIDEO.md`)**: Upload any MP4/MOV/WebM/MKV reference clip and extract pacing, cut rhythm, camera framing, and palette blueprints without copying source faces or footage.

### Live Rendered Samples (`1080×1920 @ 30fps`)
- History short (~97s): [knowledge-history.mp4](docs/demo/knowledge-history.mp4)
- Tech / GitHub Repo short (~106s): [knowledge-skills.mp4](docs/demo/knowledge-skills.mp4)

---

## Production Stack

- **Studio Frontend:** React 19 + Vite (Cloudflare Pages ready) with 9:16 karaoke preview, per-scene visual/voice editor (`/watch/{id}`), 0–100 retention scorer, and multilingual UI.
- **Backend & Render Engine:** Python 3.11 + FastAPI + Playwright + FFmpeg (`ASS` word-level karaoke via Edge-TTS / ElevenLabs / faster-whisper + BGM `sidechaincompress` ducking).
- **Hybrid Storage & Deployment:** SQLite (local/desktop), PostgreSQL, **Cloudflare D1 Worker (REST + JWT)**, **AWS EC2 deployment scripts** (`deploy/ec2`), and **1-click Windows Portable Desktop build** (`scripts/build_portable_windows.ps1`).
- **Built-in SaaS Infrastructure:** Google OAuth + JWT Auth, Credit & Tier Billing + VietQR + SePay automatic webhooks, Support Ticket Center + SMTP, and Admin Console (`/admin`).

---

## Quick Local Setup (Windows / Linux)

```powershell
git clone https://github.com/minhduy6868/omaishort---short-video-creation.git
cd omaishort---short-video-creation
copy .env.example .env

cd apps\api
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python -m playwright install chromium
.\.venv\Scripts\python.exe run.py
```

In a second terminal (`:5173`):

```powershell
cd apps\web
npm install
npm run dev
```

For full Vietnamese deployment instructions (AWS EC2, Cloudflare D1 Worker, CLI), see [README.md](README.md).

---

## Commercial License & Done-For-You Setup

| Option | Includes | Price | Link |
| :--- | :--- | :---: | :--- |
| **Commercial & White-Label License + Guided Setup** | Commercial SaaS / agency deployment rights, rebranding rights, `.env` + EC2 + D1 checklist, 1-on-1 email onboarding | **$49** (one-time) | [Get License on Payhip](https://payhip.com/b/WVYgo) |
| **Done-For-You EC2 + Cloudflare Deployment** | Full 48h production setup on your domain, Cloudflare D1, EC2 FFmpeg worker, OAuth & webhooks | **$149** | Email [minhduyy4167@gmail.com](mailto:minhduyy4167@gmail.com?subject=OmaiShort%20Done-For-You%20Setup%20(%24149)) |

Full terms: [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md)
