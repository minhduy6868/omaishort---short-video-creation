<div align="center">

# omaishort

**AI Short-Video Studio — Biến kịch bản, bài báo, chủ đề kiến thức, GitHub repo hoặc video mẫu thành video dọc `1080×1920 @ 30fps` chuẩn viral.**

[![Website](https://img.shields.io/badge/Live-omaishort.ourvibe.tech-FF5C39?logo=cloudflare&logoColor=white)](https://omaishort.ourvibe.tech)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](apps/api/requirements.txt)
[![React 19 + Vite](https://img.shields.io/badge/Studio-React%2019%20+%20Vite-646CFF?logo=vite&logoColor=white)](apps/web/package.json)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](apps/api/omaishort/main.py)
[![Cloudflare D1 + Pages](https://img.shields.io/badge/Cloud-Cloudflare%20D1%20%2B%20Pages-F38020?logo=cloudflare&logoColor=white)](apps/cloud)
[![AWS EC2 Ready](https://img.shields.io/badge/Deploy-AWS%20EC2%20Ready-232F3E?logo=amazonaws&logoColor=white)](deploy/ec2)

[English README](README_EN.md) · [Commercial License ($49) & Guided Setup](https://payhip.com/b/WVYgo)

[Demo](#demo-thực-tế) · [Tính năng nổi bật](#tính-năng-nổi-bật) · [Kiến trúc & Pipeline](#kiến-trúc--pipeline) · [Chạy Local](#chạy-local-windows--linux) · [Triển khai AWS EC2](#triển-khai-backend-lên-aws-ec2--gắn-api) · [CLI & API](#cli--api-nhanh)

</div>

---

## Tổng quan

**omaishort** được thiết kế xoay quanh **một hợp đồng dựng phim thống nhất**: mọi video ngắn đều đi qua cấu trúc giữ chân **5 nhịp (`hook → conflict → rising_action → twist → ending`)**, mỗi cảnh giữ **đúng 1 ảnh tĩnh chủ chốt (`still_id`)** chia thành **1–3 cú máy Ken Burns** (hoặc I2V cho Drama), đồng bộ thời lượng khớp tuyệt đối với giọng đọc thật, xuất phụ đề karaoke ASS nổi bật từng từ và trộn nhạc nền tự động ducking.

| Định dạng (`kind`) | Đầu vào | Hình ảnh | Giọng đọc & Chuyển động |
| --- | --- | --- | --- |
| **`drama`** | Kịch bản hoặc ý tưởng (`default`: mô-típ viral lật mặt → quả báo; `custom`: cốt truyện tự do) | **Character Bible** khóa khuôn mặt, trang phục, bối cảnh & đạo cụ xuyên suốt cảnh | Thoại nhân vật / người kể; **I2V** (Muse / Grok / WaveSpeed / HF) khi bật, fallback Ken Burns |
| **`news`** | URL bài báo hoặc bản tin tóm tắt | **Ảnh ghép biên tập (Editorial Collage)** từ ảnh bài báo & Wikimedia — không diễn viên hóa | Người dẫn tin + Ken Burns mượt (`wide`/`medium`, không `close_up`) |
| **`knowledge`** | Chủ đề (`"thuyết minh về ..."`), Wikipedia hoặc **GitHub README URL** | **Ảnh ghép tư liệu** theo từng nhịp kiến thức | Soạn kịch bản 5 nhịp (ChatGPT / LLM / Wiki) trước khi dựng ảnh + Ken Burns |

> Legacy `kind=brief` tự động ánh xạ sang `news`. Không dùng Pexels; không fork các repo tạo video rác.

---

## Demo thực tế

Hai video dưới đây được render trực tiếp bằng pipeline thật (`kind=knowledge`, `--language vi`, `1080×1920 @ 30fps`):

<table>
  <tr>
    <td align="center" width="50%">
      <p><b>Lịch sử</b> — Lý Thường Kiệt (~97s)</p>
      <a href="docs/demo/knowledge-history.mp4">
        <img src="docs/demo/knowledge-history.jpg" width="260" alt="Lý Thường Kiệt short" />
      </a>
      <br />
      <video src="docs/demo/knowledge-history.mp4" width="260" controls playsinline></video>
    </td>
    <td align="center" width="50%">
      <p><b>Tech / How-to</b> — mattpocock/skills (~106s)</p>
      <a href="docs/demo/knowledge-skills.mp4">
        <img src="docs/demo/knowledge-skills.jpg" width="260" alt="Agent skills short" />
      </a>
      <br />
      <video src="docs/demo/knowledge-skills.mp4" width="260" controls playsinline></video>
    </td>
  </tr>
</table>

Nếu trình duyệt trên GitHub không phát trực tiếp, mở file: [knowledge-history.mp4](docs/demo/knowledge-history.mp4) · [knowledge-skills.mp4](docs/demo/knowledge-skills.mp4).

---

## Tính năng nổi bật

- **Viral Retention Engine & Chấm điểm 0–100:** Đánh giá kịch bản trực tiếp trên 5 trục (*Hook 0–3s*, *Khoảng trống tò mò & Twist*, *Nhịp nói & Thời lượng*, *Giá trị & Kết đọng*, *Độ giàu hình ảnh*), đi kèm **8 công thức Viral 1 bấm**, **Tối ưu Viral (AI)** và **4 phong cách phụ đề karaoke** xem trước 9:16 trực tiếp.
- **Dịch ngược Video mẫu (Shot-by-Shot Blueprints):** Tải lên bất kỳ video tham chiếu nào (MP4/MOV/WebM/MKV ≤ 120MB) → FFmpeg + Pillow + VLM tùy chọn (`REA_VLM_*` / Gemini / OpenAI) bóc từng shot, nhịp cắt, góc máy, bảng màu và xuất bản vẽ **`VIDEO.md`** để áp dụng nhịp & cấu trúc cho video mới *(không sao chép khuôn mặt hay footage gốc)*.
- **Duyệt & chỉnh sửa sâu từng cảnh (`/watch/{id}`):** Hỗ trợ chế độ **Tạm dừng sau Ảnh + Lời** để biên tập từng beat 5 phần, sửa lời thoại, đổi ảnh từng cảnh (tạo lại từ Grok / ChatGPT / Web hoặc tải ảnh từ máy), tinh chỉnh camera/motion rồi bấm **Xuất MP4**.
- **Hệ sinh thái AI Agent & Local Provider Hubs (`/account`):** Mọi người dùng đã đăng nhập có thể kết nối **ChatGPT Web**, **Muse Hub**, **Grok Hub** và **ElevenLabs** ngay trên giao diện Tài khoản, hoặc cấu hình API key chuẩn HTTP (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `XAI_API_KEY`, `WAVESPEED_API_KEY`, `HF_TOKEN`).
- **Tài khoản, Billing & Hỗ trợ hoàn chỉnh:** Đăng ký/đăng nhập (scrypt + HS256 JWT + rotating refresh), **Google OAuth**, hệ thống **Credit / Gói cước + VietQR + Webhook SePay tự động kích hoạt**, **Trung tâm Hỗ trợ (Ticket + Email SMTP)** và **Admin Console (`/admin`)** với 2 giao diện **Khối thô (`brutal`)** / **Gối mềm (`soft`)**.
- **Kiến trúc Hybrid linh hoạt:** Hỗ trợ **SQLite local**, **PostgreSQL**, **Cloudflare D1 (Worker REST + JWT)** và triển khai backend tập trung trên **AWS EC2**. Video MP4 luôn được quản lý gọn gàng kèm công cụ dọn file tạm & nén lưu trữ.

---

## Kiến trúc & Pipeline

```text
Input (Drama / News URL / Knowledge / GitHub / Video Mẫu)
  │
  ├─► [1] Analyze ──► Character Bible (passport) + 5 Beats (hook → conflict → rising → twist → ending)
  ├─► [2] Plan    ──► Storyboard (1 still_id / scene, 1–3 shots sharing still_id) + Blueprint Lenses
  ├─► [3] Refs    ──► Passport tham chiếu khuôn mặt / bối cảnh / đạo cụ (Drama)
  ├─► [4] Stills  ──► Ảnh 9:16 theo từng cảnh (song song với TTS)
  ├─► [5] TTS     ──► Giọng đọc thật (ElevenLabs / Edge-TTS) + Rescale thời lượng khớp audio
  ├─► [6] Caption ──► Phụ đề Karaoke ASS từng từ (Edge-TTS word stamps / faster-whisper)
  └─► [7] Render  ──► I2V (Drama nếu bật) hoặc FFmpeg Ken Burns + BGM Sidechain Duck ──► 1080×1920 MP4
```

```mermaid
flowchart LR
  FE["Web Studio (Cloudflare Pages / Vite)\nVITE_API_BASE_URL"] -->|HTTPS REST + JWT + Media Token| BE["Backend API + FFmpeg Engine\n(AWS EC2 / Local PC :8765)"]
  BE -->|Metadata, Auth, Billing, Templates| DB["Cloudflare D1 Worker / SQLite / PostgreSQL"]
  BE -->|Stills, Audio, Karaoke ASS, MP4| DISK["Local / EBS Volume (data/jobs/)"]
```

---

## Chạy Local (Windows / Linux)

### 1. Cài đặt Backend (`apps/api`)

```powershell
git clone https://github.com/minhduy6868/omaishort---short-video-creation.git
cd omaishort---short-video-creation
copy .env.example .env

cd apps\api
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python -m playwright install chromium
```

### 2. Chạy Backend + Frontend Studio

Mở terminal 1 — chạy FastAPI (`:8765`):

```powershell
cd apps\api
.\.venv\Scripts\python.exe run.py
```

Mở terminal 2 — chạy Vite Studio (`:5173`, tự proxy sang `:8765`):

```powershell
cd apps\web
npm install
npm run dev
```

Truy cập **http://127.0.0.1:5173** (Landing: `/vi`, Studio: `/work`). Tài khoản đầu tiên đăng ký tự động nhận quyền **`operator`** (Admin); các tài khoản sau nhận quyền **`creator`** kèm gói dùng thử miễn phí.

### 3. Đóng gói Desktop Windows Portable (1 click, không cần cài Python)

```powershell
cd apps\web && npm run build
cd ..\..
.\apps\desktop\omaishort.ps1          # Chạy dạng cửa sổ desktop tại http://127.0.0.1:8765
# Hoặc build gói .zip phân phối:
.\scripts\build_portable_windows.ps1
```

---

## Triển khai Backend lên AWS EC2 & Gắn API

`omaishort` hỗ trợ đầy đủ 2 mô hình triển khai EC2 với bộ script dựng sẵn trong [`deploy/ec2/`](deploy/ec2/):

- **Mô hình A (Khuyên dùng — Tách FE & BE):** Frontend chạy trên **Cloudflare Pages** (`https://omaishort.ourvibe.tech`), gọi API Backend & FFmpeg render trên **AWS EC2** (`https://api.omaishort.ourvibe.tech` hoặc `http://<EC2_PUBLIC_IP>:8765`).
- **Mô hình B (All-in-One trên 1 máy EC2):** EC2 phục vụ đồng thời cả Frontend tĩnh (`apps/web/dist`) lẫn Backend FastAPI trên cùng một domain **`https://omaishort.ourvibe.tech`** (đặt `SERVE_WEB_DIST=1` trong `.env`).

### Bước 1: Chuẩn bị EC2 Instance

- **Khuyến nghị cấu hình:** Ubuntu `22.04` / `24.04 LTS`, tối thiểu `t3.medium` (2 vCPU, 4 GB RAM, 30+ GB EBS gp3) để FFmpeg & Whisper chạy mượt.
- **Security Group (Inbound Rules):**
  - `22` (SSH — giới hạn IP của bạn)
  - `80` (HTTP — Nginx & Certbot)
  - `443` (HTTPS — Nginx)
  - `8765` *(chỉ mở nếu bạn test trực tiếp qua `http://<EC2_IP>:8765` mà chưa dùng Nginx)*

### Bước 2: Cài đặt tự động trên EC2 (Systemd + Nginx)

SSH vào EC2 và chạy:

```bash
git clone https://github.com/minhduy6868/omaishort---short-video-creation.git ~/omaishort
cd ~/omaishort
chmod +x deploy/ec2/setup_ec2.sh
sudo bash deploy/ec2/setup_ec2.sh
```

Script tự động cài Python, FFmpeg, font tiếng Việt (`fonts-noto-core`, `fonts-dejavu-core`), Nginx, tạo `.env` mẫu, đăng ký dịch vụ `omaishort-api.service` và kiểm tra `/health`.

> **Nếu muốn chạy bằng Docker trên EC2:**
> ```bash
> cp .env.example .env   # Chỉnh sửa các biến bên dưới
> docker compose -f deploy/ec2/docker-compose.yml up -d --build
> ```

### Bước 3: Cấu hình `.env` trên EC2 để gắn API an toàn

Mở `~/omaishort/.env` trên EC2 và thiết lập:

```env
# --- Mạng & CORS cho Frontend (omaishort.ourvibe.tech) ---
API_HOST=127.0.0.1                  # Dùng 0.0.0.0 nếu chạy Docker hoặc không qua Nginx
API_PORT=8765
PUBLIC_WEB_ORIGIN=https://omaishort.ourvibe.tech
CORS_ORIGINS=https://omaishort.ourvibe.tech,https://omaishort.pages.dev

# Khi FE (Cloudflare Pages) và BE (EC2 HTTPS) khác domain:
AUTH_COOKIE_SECURE=1
AUTH_COOKIE_SAMESITE=none
# (Nếu test tạm bằng HTTP IP http://<EC2_IP>:8765 thì để AUTH_COOKIE_SECURE=0 và AUTH_COOKIE_SAMESITE=lax;
#  frontend đã tự hỗ trợ Bearer JWT + ?token= cho <video>/<img>/Tải MP4!)

# --- Database (chọn 1 trong 3) ---
# 1) SQLite ngay trên ổ EBS của EC2 (mặc định, nhanh nhất):
DATABASE_URL=sqlite:////home/ubuntu/omaishort/data/omaishort.db
# 2) Hoặc đồng bộ tài khoản/billing qua Cloudflare D1 Worker:
# CLOUD_API_URL=https://omaishort-db.<subdomain>.workers.dev
# 3) Hoặc PostgreSQL / RDS:
# DATABASE_URL=postgresql://user:pass@host:5432/omaishort

# --- AI Providers (điền key bạn có) ---
OPENAI_API_KEY=
GEMINI_API_KEY=
XAI_API_KEY=
ELEVENLABS_API_KEY=

# --- Google OAuth & SePay Webhook (tùy chọn) ---
# GOOGLE_CLIENT_ID=
# GOOGLE_CLIENT_SECRET=
# GOOGLE_REDIRECT_URI=https://api.omaishort.ourvibe.tech/auth/google/callback
# SEPAY_ENABLED=1
# SEPAY_WEBHOOK_SECRET=
```

Sau khi sửa `.env`, khởi động lại dịch vụ và gắn SSL miễn phí:

```bash
sudo systemctl restart omaishort-api
sudo systemctl status omaishort-api

# Gắn HTTPS với Let's Encrypt (trỏ DNS A record omaishort.ourvibe.tech / api.omaishort.ourvibe.tech về IP EC2):
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d omaishort.ourvibe.tech -d api.omaishort.ourvibe.tech
```

### Bước 4: Gắn URL Backend EC2 vào Frontend

Chọn 1 trong 3 cách (tùy nơi bạn chạy Frontend):

1. **Cloudflare Pages tự động qua GitHub Actions (`.github/workflows/cd-pages.yml`):**
   - Vào GitHub Repo → **Settings → Secrets and variables → Actions → Variables** → tạo biến:
     - `VITE_API_BASE_URL` = `https://api.omaishort.ourvibe.tech` *(hoặc `http://<EC2_PUBLIC_IP>:8765`)*
   - Push lên `main` hoặc chạy lại workflow **cd-pages** — bản build web sẽ tự động gọi toàn bộ API, ảnh still, `<video>` và `Tải MP4` về EC2 của bạn.
2. **Build thủ công hoặc Dev local trỏ thẳng tới EC2:**
   ```powershell
   # Build production trỏ tới EC2:
   cd apps\web
   $env:VITE_API_BASE_URL="https://api.omaishort.ourvibe.tech"
   npm run build

   # Hoặc chạy Vite dev local nhưng dùng BE trên EC2:
   $env:VITE_API_PROXY_TARGET="https://api.omaishort.ourvibe.tech"
   npm run dev
   ```
3. **All-in-One trên chính EC2 (không cần Cloudflare Pages):**
   ```bash
   cd ~/omaishort/apps/web && npm ci && npm run build
   echo "SERVE_WEB_DIST=1" >> ~/omaishort/.env
   sudo systemctl restart omaishort-api
   ```
   Truy cập thẳng **`https://omaishort.ourvibe.tech`**.

### Kiểm tra nhanh sau khi gắn EC2

```bash
curl -i https://api.omaishort.ourvibe.tech/health
# => {"status":"ok"}

curl -i -H "Origin: https://omaishort.ourvibe.tech" https://api.omaishort.ourvibe.tech/site/theme
# => HTTP 200 kèm header Access-Control-Allow-Origin: https://omaishort.ourvibe.tech
```

---

## CLI & API nhanh

### Chạy CLI (từ thư mục `apps/api`)

```powershell
# Drama (từ file kịch bản mẫu)
.\.venv\Scripts\python.exe -m omaishort ..\..\samples\confession-60s.md --voice en-female-us --shape custom

# Drama (từ ý tưởng theo mô-típ viral)
.\.venv\Scripts\python.exe -m omaishort "Một nhân viên mới bị quản lý sỉ nhục giữa sảnh công ty." --kind drama --mode idea --shape default --language vi

# Knowledge (chủ đề hoặc GitHub README)
.\.venv\Scripts\python.exe -m omaishort "thuyết minh về Lý Thường Kiệt" --kind knowledge --language vi
.\.venv\Scripts\python.exe -m omaishort "https://github.com/mattpocock/skills" --kind knowledge --language vi

# News (URL bài báo)
.\.venv\Scripts\python.exe -m omaishort "https://vnexpress.net/..." --kind news --language vi

# Dịch ngược video mẫu thành blueprint VIDEO.md
.\.venv\Scripts\python.exe -m omaishort --reverse path\to\reference.mp4 --language vi
```

### Thứ tự ưu tiên AI Providers

| Giai đoạn | Chuỗi ưu tiên (tự fallback, không crash khi thiếu key) |
| --- | --- |
| **Kịch bản (LLM)** | ChatGPT Web → OpenAI-compatible HTTP (`OPENAI_API_KEY` / Ollama) → Wiki / README / Local fallback |
| **Ảnh tĩnh (Stills)** | Pollinations (miễn phí) → Gemini API (`GEMINI_API_KEY`) → xAI Grok (`XAI_API_KEY`) → OpenAI Images → Placeholder |
| **Chuyển động (Motion)** | **Drama:** Muse Hub → Grok Hub → Grok API → HF Spaces → WaveSpeed Wan → Pollinations Wan → Ken Burns. **News / Knowledge:** Ken Burns only |
| **Giọng đọc (TTS)** | ElevenLabs (`ELEVENLABS_API_KEY` / Hub) → Microsoft Edge-TTS (miễn phí, hỗ trợ chuẩn `vi`/`en`) |
| **Dịch ngược VLM** | `REA_VLM_*` → Gemini Vision (`GEMINI_VISION_MODEL`) → OpenAI Vision → FFmpeg + Pillow forensics |

### Nhóm API chính

- **Health & Public:** `GET /health` · `GET /providers` · `GET /voices` · `GET /site/theme` · `GET /scripts/presets`
- **Auth & OAuth:** `POST /auth/register` · `/auth/login` · `/auth/refresh` · `/auth/logout` · `GET /auth/me` · `/auth/google/*` · `/auth/forgot-password` · `/auth/reset-password`
- **Jobs & Editor:** `POST /jobs` · `GET /jobs` · `GET/PATCH/DELETE /jobs/{id}` · `/jobs/{id}/structure` · `/jobs/{id}/scenes/{idx}` · `/pause` · `/resume` · `/rerender` · `/download`
- **Viral & Reverse:** `POST /scripts/draft` · `/scripts/rewrite` · `/scripts/viral-score` · `/scripts/viral-boost` · `POST /templates/reverse` · `GET/DELETE /templates`
- **Billing, Support & Admin:** `/billing/*` · `/billing/webhooks/sepay` · `/support/*` · `/admin/*` · `/storage/videos`

---

## Cấu trúc dự án

| Thư mục | Vai trò |
| --- | --- |
| `apps/api/` | Backend FastAPI, pipeline dựng video 7 bước, CLI, auth/billing/support |
| `apps/web/` | React 19 + Vite Studio & Landing Page đa ngôn ngữ (`vi`/`en`/`ja`) |
| `apps/cloud/` | Cloudflare Worker REST + JWT API và schema Cloudflare D1 |
| `apps/desktop/` | Launcher cửa sổ desktop Windows (phục vụ chung FE + BE) |
| `apps/remotion/` | Remotion preview reader (đọc `timeline.json`, không thay thế FFmpeg) |
| `deploy/ec2/` | Script setup EC2 Ubuntu, `systemd`, `nginx`, `Dockerfile` & `docker-compose.yml` |
| `packages/schema/` | Pydantic models & hợp đồng JSON Schema dùng chung |
| `prompts/` | System prompts cho Story Analyzer, Scene Planner, News & Knowledge |
| `scripts/` | Build Windows portable, deploy Cloudflare Worker, sync agent skills |
| `tests/` | Bộ test tự động `pytest` (engine, API, cloud mode, billing, Playwright E2E) |

---

## Kiểm thử

```powershell
# 1. Backend + Engine + E2E tests
.\apps\api\.venv\Scripts\python.exe -m pytest -q

# 2. Cloudflare Worker D1 tests
node --test apps\cloud\test_worker.mjs

# 3. Frontend TypeScript & production bundle check
cd apps\web && npm run build
```

---

## Tài liệu chi tiết

- Hợp đồng sản phẩm: [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md)
- Xác thực, Google OAuth & đính kèm: [docs/AUTH.md](docs/AUTH.md)
- Gói cước, VietQR & SePay Webhook: [docs/BILLING.md](docs/BILLING.md)
- Hướng dẫn bàn giao & vận hành: [docs/HANDOVER.md](docs/HANDOVER.md)
- Ghi chú nghiên cứu & lộ trình: [docs/RESEARCH.md](docs/RESEARCH.md) · [docs/ROADMAP.md](docs/ROADMAP.md)
- Quy ước cho AI coding agents: [AGENTS.md](AGENTS.md)
