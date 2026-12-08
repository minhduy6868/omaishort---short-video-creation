<div align="center">

# omaishort

**Từ kịch bản, bài báo hoặc chủ đề kiến thức đến video dọc có giọng đọc và phụ đề karaoke.**

Drama · News · Knowledge · `1080 × 1920` · `30 fps`

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](apps/api/requirements.txt)
[![React](https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white)](apps/web/package.json)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](apps/api/omaishort/main.py)
[![CI](https://github.com/minhduy6868/omaishort---short-video-creation/actions/workflows/ci.yml/badge.svg)](https://github.com/minhduy6868/omaishort---short-video-creation/actions/workflows/ci.yml)

[Website](https://omaishort.ourvibe.tech) · [Tải Windows](https://github.com/minhduy6868/omaishort---short-video-creation/releases/latest) · [English](README_EN.md) · [Giấy phép](COMMERCIAL-LICENSE.md)

[Xem demo](#demo) · [Các kiểu video](#cac-kieu-video) · [Chạy local](#chay-local) · [API](#api) · [Triển khai](#trien-khai) · [Tài liệu](#tai-lieu)

</div>

omaishort là studio tạo video ngắn theo quy trình **soạn nội dung → chia cảnh → tạo ảnh và giọng đọc → duyệt từng cảnh → xuất MP4**. Bạn có thể giữ cốt truyện tự viết, chuyển bài báo thành bản tin, hoặc giải thích một chủ đề/GitHub repo bằng hình tư liệu.

**Chọn cách sử dụng:** tải bản Windows để dựng trên máy hoặc chạy từ source để phát triển. Website và API trên EC2 chỉ phục vụ giới thiệu, tài khoản, gói cước và tải Desktop Tool. Các cấu hình EC2 ép `WEB_PORTAL_ONLY=1` để chặn tạo/render video, phân tích video mẫu và mở AI Hub; việc dựng video nằm trên máy người dùng.

<a id="demo"></a>

## Demo

### Video đã render

Hai video Knowledge này được tạo bằng pipeline của dự án, có giọng đọc tiếng Việt, phụ đề karaoke và chuyển động Ken Burns. File demo là bản xem trước **540 × 960 / 30 fps**; đầu ra của engine là **1080 × 1920 / 30 fps**. Bấm ảnh để mở MP4.

<table>
  <tr>
    <td align="center" width="50%">
      <a href="docs/demo/knowledge-history.mp4">
        <img src="docs/demo/knowledge-history.jpg" width="240" alt="Video lịch sử Lý Thường Kiệt với phụ đề tiếng Việt" />
      </a>
      <p><b>Lịch sử · Lý Thường Kiệt</b> · ~97 giây</p>
      <p>Chủ đề → thuyết minh → ảnh tư liệu → video dọc.</p>
      <a href="docs/demo/knowledge-history.mp4">Mở video MP4</a>
    </td>
    <td align="center" width="50%">
      <a href="docs/demo/knowledge-skills.mp4">
        <img src="docs/demo/knowledge-skills.jpg" width="240" alt="Video giới thiệu GitHub repo mattpocock/skills" />
      </a>
      <p><b>Tech / GitHub · mattpocock/skills</b> · ~106 giây</p>
      <p>README của repo → kịch bản giải thích → video dọc.</p>
      <a href="docs/demo/knowledge-skills.mp4">Mở video MP4</a>
    </td>
  </tr>
</table>

> Nếu GitHub mở trang file, chọn **View raw / Download** để xem hoặc tải. Các MP4 mẫu hiện có đều thuộc `knowledge`; Drama và News có ảnh giao diện, đầu vào mẫu và cách chạy bên dưới.

### Giao diện Studio

Ảnh chụp từ ứng dụng local với tài khoản demo, dùng giao diện **Khối thô**. Studio còn có giao diện **Gối mềm** do quản trị viên chọn.

![Studio Knowledge: nhập chủ đề, thiết lập dựng và ảnh tham chiếu](docs/demo/studio-knowledge.png)

<details>
<summary>Xem màn hình tạo Drama và News</summary>

**Drama — kịch bản, nhân vật và phong cách kể chuyện**

![Màn hình tạo video Drama](docs/demo/studio-drama.png)

**News — bản tin hoặc bài báo và ảnh biên tập**

![Màn hình tạo video News](docs/demo/studio-news.png)

</details>

<a id="cac-kieu-video"></a>

## Các kiểu video và đầu vào mẫu

| Kiểu | Đầu vào | Hình ảnh và chuyển động | Mẫu để thử |
| --- | --- | --- | --- |
| **Drama · tự viết** | Kịch bản hoặc truyện riêng; chọn `custom` | Character Bible giữ tham chiếu nhân vật, bối cảnh, đạo cụ; I2V khi provider sẵn sàng, Ken Burns khi fallback | [Tự sự 60 giây](samples/confession-60s.md), [đối thoại tiếng Việt](samples/dialogue-60s.md) |
| **Drama · mô-típ viral** | Ý tưởng và nhân vật; chọn `default` | Bị coi thường → hé lộ → quả báo, qua 5 nhịp | “Một nhân viên dọn phòng bị vị khách coi thường giữa sảnh khách sạn. Không ai biết cô là người sáng lập.” |
| **News** | URL bài báo hoặc bản tin đã dán | Ảnh bài báo/tư liệu theo diễn biến; giọng dẫn tin + Ken Burns | [Bản tin mẫu](samples/brief-60s.md) — fixture để thử luồng dựng |
| **Knowledge · chủ đề** | Câu hỏi hoặc chủ đề cần giải thích | Lời thuyết minh, ảnh theo từng nhịp kiến thức + Ken Burns | [Chủ đề mẫu](samples/knowledge-topic.md), “Thuyết minh về Lý Thường Kiệt” |
| **Knowledge · GitHub** | URL repo có README | Nội dung dự án → lời giải thích và ảnh minh họa + Ken Burns | `https://github.com/mattpocock/skills` |

Drama có `infer` để tự suy ra cách kể, `default` để dùng mô-típ viral và `custom` để giữ cốt truyện riêng. News/Knowledge dùng ảnh biên tập và người dẫn chuyện. `kind=brief` cũ ánh xạ sang `news`.

**Video tham chiếu:** tải MP4/MOV/WebM/MKV (tối đa 120 MB) để phân tích nhịp cắt, góc máy và bảng màu thành `VIDEO.md`, rồi áp dụng blueprint cho video mới. Nội dung và ảnh mới vẫn được tạo từ đầu vào của bạn.

### Thử một video trong Studio

1. Đăng nhập rồi mở **Drama**, **News** hoặc **Kiến thức**.
2. Dán nội dung/URL; chọn ngôn ngữ, giọng đọc và thời lượng mục tiêu. Có thể thêm ảnh nhân vật, tư liệu, bối cảnh hoặc logo.
3. Dùng mẫu kịch bản, chấm điểm giữ chân `0–100`, viết lại bằng AI hoặc chọn preset phụ đề nếu cần.
4. Tạo video và theo dõi tiến trình. Mặc định job dừng ở **Ảnh + Lời** để bạn duyệt ảnh, sửa lời đọc hoặc thay ảnh từng cảnh.
5. Bấm **Xuất MP4** để tiếp tục phụ đề và render; xem tại `/watch/{id}` rồi tải về.

Thời lượng cuối khớp giọng đọc thực tế nên có thể khác mục tiêu. Mỗi cảnh dùng **một ảnh chính**, chia thành **1–3 cú máy** cùng `still_id`. I2V chỉ dùng cho Drama; chế độ thực tế ghi trong `render/motion.json`: `kenburns`, `i2v` hoặc `mixed`.

## Những gì đã có

| Nhóm | Khả năng |
| --- | --- |
| **Biên tập** | Kịch bản 5 nhịp, storyboard, sửa lời/ảnh, tạo lại hoặc tải ảnh thay thế, preview 9:16 |
| **Hình và tiếng** | Character Bible cho Drama; ảnh tư liệu cho News/Knowledge; Edge-TTS/ElevenLabs; phụ đề ASS từng từ; nhạc nền ducking dưới giọng đọc |
| **Tham chiếu** | Ảnh nhân vật/bối cảnh/đạo cụ/logo và blueprint nhịp dựng từ video mẫu |
| **Tài khoản** | Email/mật khẩu, JWT, Google OAuth tùy cấu hình; quyền `creator` và `operator` |
| **Gói cước** | Creator mới mặc định có **5 credit / 14 ngày**; một job HTTP giữ 1 credit và hoàn khi thất bại; mã mời mặc định thưởng `+2` cho người mời, `+1` cho người được mời |
| **Thanh toán** | VietQR/chuyển khoản, PayPal, USDT BEP20; SePay tự xác nhận khi có webhook. PayPal/USDT hiện cần operator duyệt |
| **Vận hành** | Admin Console, ticket hỗ trợ, SMTP tùy chọn, quản lý video local và dọn artifact |

Quản trị viên có thể điều chỉnh các giá trị gói cước. Xem [credit và thanh toán](docs/BILLING.md).

<a id="chay-local"></a>

## Chạy local

### Cách 1 — Windows Portable

Tải `omaishort-win-x64.zip` tại [Releases](https://github.com/minhduy6868/omaishort---short-video-creation/releases/latest), giải nén rồi mở **`Omaishort.bat`**. Bản portable đóng gói Python, FFmpeg và Studio; không cần cài riêng Python/Node. Xem [hướng dẫn bàn giao](docs/HANDOVER.md) để phát hành bản có tài khoản cloud.

### Cách 2 — Chạy từ source

Cần **Python 3.11+**, **Node.js 22** (theo CI) và npm. FFmpeg cần hỗ trợ ASS/libass; engine dùng FFmpeg trên `PATH` hoặc bản đi kèm `imageio-ffmpeg`. Các provider từ xa cần Internet và tài khoản/key tương ứng.

```bash
git clone https://github.com/minhduy6868/omaishort---short-video-creation.git
cd omaishort---short-video-creation
```

<details open>
<summary><b>Windows / PowerShell</b></summary>

Từ thư mục gốc repo:

```powershell
Copy-Item .env.example .env
python -m venv apps/api/.venv
.\apps\api\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.txt -r apps/api/requirements-dev.txt
.\apps\api\.venv\Scripts\python.exe -m playwright install chromium
```

Trong `.env`, đặt SQLite bằng đường dẫn **tuyệt đối** phù hợp vị trí clone:

```dotenv
DATABASE_URL=sqlite:///D:/projects/omaishort/data/omaishort.db
API_HOST=127.0.0.1
API_PORT=8765
```

Terminal 1 — backend:

```powershell
cd apps/api
.\.venv\Scripts\python.exe run.py
```

Terminal 2 — frontend, bắt đầu từ thư mục gốc repo:

```powershell
cd apps/web
npm ci
npm run dev
```

</details>

<details>
<summary><b>Linux / Bash</b></summary>

Từ thư mục gốc repo (Ubuntu cần có `python3-venv`):

```bash
cp .env.example .env
python3 -m venv apps/api/.venv
apps/api/.venv/bin/python -m pip install -r apps/api/requirements.txt -r apps/api/requirements-dev.txt
apps/api/.venv/bin/python -m playwright install --with-deps chromium
```

Trong `.env`, đặt đường dẫn tuyệt đối của repo, ví dụ:

```dotenv
DATABASE_URL=sqlite:////home/you/omaishort/data/omaishort.db
API_HOST=127.0.0.1
API_PORT=8765
```

Terminal 1:

```bash
cd apps/api
.venv/bin/python run.py
```

Terminal 2, bắt đầu từ thư mục gốc repo:

```bash
cd apps/web
npm ci
npm run dev
```

</details>

Mở **[Studio local](http://127.0.0.1:5173/work)**, **[landing tiếng Việt](http://127.0.0.1:5173/vi)** hoặc **[Swagger API](http://127.0.0.1:8765/docs)**. Với database local mới, tài khoản đầu tiên là `operator`; các tài khoản tiếp theo là `creator` và nhận trial.

> Nếu không đặt SQLite, D1 hoặc cloud mode, backend mặc định tìm PostgreSQL ở `127.0.0.1:5432`. Chọn `DATABASE_URL` rõ ràng; PostgreSQL có [script khởi tạo](scripts/init_postgres.sql). Vite local đã proxy API sang cổng `8765`.

### Chọn provider

Sửa [`.env.example`](.env.example) sau khi sao chép thành `.env`; xem trạng thái ở `GET /providers` hoặc Tài khoản trên ứng dụng local.

| Công việc | Lựa chọn tích hợp | Cấu hình chính |
| --- | --- | --- |
| Viết kịch bản | ChatGPT Web cho Knowledge; HTTP tương thích OpenAI/Ollama; fallback từ nguồn | `CHATGPT_WEB_ENABLED`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL` |
| Tạo ảnh | Pollinations → Gemini → xAI → OpenAI; News/Knowledge ưu tiên ảnh tư liệu | `POLLINATIONS_*`, `GEMINI_API_KEY`, `XAI_API_KEY`, `OPENAI_API_KEY` |
| Giọng đọc | ElevenLabs hoặc Edge-TTS | `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`; giọng mặc định theo `vi`/`en` |
| I2V cho Drama | Muse/Grok Hub, xAI HTTP, HF Spaces, WaveSpeed, Pollinations; Ken Burns dự phòng | `XAI_API_KEY`, `HF_TOKEN`, `WAVESPEED_API_KEY`, `POLLINATIONS_KEY`; Hub cần đăng nhập |
| Phân tích video | VLM tương thích HTTP, Gemini/OpenAI Vision; FFmpeg/Pillow khi thiếu VLM | `REA_VLM_*`, `GEMINI_API_KEY`, `OPENAI_API_KEY` |

Khả năng sử dụng và chi phí phụ thuộc provider. Khi yêu cầu ảnh thật mà provider ảnh đều thất bại, job có thể dừng để tránh xuất placeholder. Ken Burns là chuyển động máy quay trên ảnh tĩnh.

<a id="api"></a>

## Demo API

Đăng ký tài khoản qua Studio local trước. Đăng nhập bằng PowerShell:

```powershell
$base = 'http://127.0.0.1:8765'
$credential = Get-Credential -Message 'Email và mật khẩu tài khoản Studio local'
$loginBody = @{
    email = $credential.UserName
    password = $credential.GetNetworkCredential().Password
} | ConvertTo-Json
$session = Invoke-RestMethod "$base/auth/login" -Method Post -ContentType 'application/json' -Body $loginBody
$headers = @{ Authorization = "Bearer $($session.access_token)" }
```

### Knowledge — tạo video và tải MP4

`pause_before_render=false` cho phép chạy hết quy trình, không cần duyệt giữa chừng:

```powershell
$body = @{
    kind = 'knowledge'
    mode = 'script'
    text = 'Thuyết minh về Lý Thường Kiệt'
    language = 'vi'
    target_seconds = 90
    mix = @{ pause_before_render = $false }
} | ConvertTo-Json -Depth 5
$job = Invoke-RestMethod "$base/jobs" -Method Post -Headers $headers -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body))

do {
    Start-Sleep -Seconds 2
    $state = Invoke-RestMethod "$base/jobs/$($job.id)" -Headers $headers
    Write-Host "$($state.status) / $($state.stage) / $($state.progress)"
} while ($state.status -notin @('done', 'failed', 'paused'))

if ($state.status -eq 'done') {
    Invoke-WebRequest "$base/jobs/$($job.id)/download" -Headers $headers -OutFile 'demo-knowledge.mp4'
} elseif ($state.status -eq 'paused') {
    Write-Host "Mở http://127.0.0.1:5173/watch/$($job.id) để duyệt và tiếp tục."
} else {
    throw $state.error
}
```

### Drama, News và GitHub

Giữ cách gửi `POST /jobs` ở trên và thay payload. Có thể thử JSON trong Swagger sau khi xác thực bằng Bearer token.

<details>
<summary>Drama · ý tưởng theo mô-típ viral</summary>

```json
{
  "kind": "drama",
  "mode": "idea",
  "drama_shape": "default",
  "text": "Một nhân viên dọn phòng bị vị khách coi thường giữa sảnh khách sạn. Không ai biết cô là người sáng lập.",
  "language": "vi",
  "target_seconds": 60,
  "mix": { "pause_before_render": false }
}
```

Với truyện tự viết, đặt `mode=script`, `drama_shape=custom` và thay `text` bằng [kịch bản mẫu](samples/dialogue-60s.md).

</details>

<details>
<summary>News · bản tin giả lập để thử luồng dựng</summary>

```json
{
  "kind": "news",
  "mode": "script",
  "text": "Bản tin giả lập: Thư viện thành phố mở phòng đọc buổi tối. Ban đầu chỉ hai phòng hoạt động vì thiếu nhân sự. Sau tuần thử nghiệm, nhóm tình nguyện hỗ trợ thêm ba buổi mỗi tuần. Lịch mới ưu tiên học sinh và người đi làm. Người đọc cần kiểm tra lịch đăng ký trước khi đến.",
  "language": "vi",
  "target_seconds": 30,
  "mix": { "pause_before_render": false }
}
```

Với bài báo thật, Studio nhận URL trực tiếp; API nhận `source_url` kèm nội dung bài trong `text` theo [hợp đồng đầu vào](docs/REQUIREMENTS.md).

</details>

<details>
<summary>Knowledge · GitHub README</summary>

```json
{
  "kind": "knowledge",
  "mode": "script",
  "text": "Giới thiệu dự án mattpocock/skills: giải quyết vấn đề gì, cách dùng và ai sẽ thấy hữu ích.",
  "source_url": "https://github.com/mattpocock/skills",
  "language": "vi",
  "target_seconds": 90,
  "mix": { "pause_before_render": false }
}
```

</details>

Route jobs, upload, sửa cảnh, billing và support được liệt kê đầy đủ tại **`/docs`**. Media và tải MP4 cũng yêu cầu xác thực.

### CLI và video tham chiếu

Từ `apps/api` trên Windows (Linux thay Python bằng `.venv/bin/python`):

```powershell
.\.venv\Scripts\python.exe -m omaishort --help
.\.venv\Scripts\python.exe -m omaishort --reverse 'D:\videos\reference.mp4' --language vi
```

Reverse xuất blueprint cùng đường dẫn `VIDEO.md` và `blueprint.json`. CLI cũng nhận kịch bản/URL với `--kind`, `--shape`, `--voice`, `--language`; bản hiện tại kế thừa chế độ dừng duyệt mặc định nên ví dụ xuất MP4 tự động ở trên dùng API để đặt `pause_before_render=false`.

## Pipeline và dữ liệu

```mermaid
flowchart LR
  Input["Kịch bản / Bài báo / Chủ đề / GitHub"] --> Analyze["Analyze: nội dung, 5 nhịp"]
  Analyze --> Plan["Plan: storyboard"]
  Plan --> Refs["Refs: tham chiếu"]
  Refs --> Stills["Stills: ảnh từng cảnh"]
  Stills --> TTS["TTS: giọng đọc, khớp thời lượng"]
  TTS --> Review["Duyệt Ảnh + Lời"]
  Review --> Captions["Captions: karaoke ASS"]
  Captions --> Render["Render: I2V / Ken Burns + nhạc"]
  Render --> MP4["MP4 1080 × 1920 / 30 fps"]
```

Knowledge từ chủ đề hoặc GitHub có bước soạn `script.json` trước Analyze. Nhịp nội bộ là `hook → conflict → rising_action → twist → ending`; News dùng chúng cho diễn biến tin, Knowledge dùng cho lập luận. Storyboard co giãn theo thời lượng audio thật sau TTS.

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

Metadata/tài khoản có thể ở SQLite, PostgreSQL hoặc Cloudflare D1. Ảnh, audio và MP4 nằm ở ổ đĩa máy render; Pages/Workers không chạy FFmpeg. `timeline.json` là hợp đồng cho preview Remotion; renderer chính là FFmpeg.

<a id="trien-khai"></a>

## Triển khai và đóng gói

| Mô hình | Khi nào dùng | Cấu hình |
| --- | --- | --- |
| **Local / Desktop** | Dựng trên máy cá nhân | SQLite hoặc `CLOUD_API_URL` để dùng tài khoản cloud |
| **Cloudflare + Desktop** | Portal công khai, tài khoản tập trung; render local | Pages + Worker/D1 + portable; xem [HANDOVER.md](docs/HANDOVER.md) |
| **EC2 + frontend riêng** | Tài khoản và gói cước, không xử lý video | API HTTPS với `WEB_PORTAL_ONLY=1`; frontend đặt `VITE_API_BASE_URL` |
| **EC2 cùng origin** | Một máy phục vụ portal và API tài khoản | Build `apps/web/dist`, đặt `SERVE_WEB_DIST=1`; EC2 vẫn chặn xử lý video |

### Docker trên EC2 / Linux

Từ thư mục gốc, tạo và chỉnh `.env` trước khi chạy:

```bash
cp .env.example .env
docker compose -f deploy/ec2/docker-compose.yml up -d --build
curl http://127.0.0.1:8765/health
```

Compose lưu artifact ở `data/` trên host và mặc định dùng SQLite trong container. Có sẵn [Dockerfile](deploy/ec2/Dockerfile), [setup systemd](deploy/ec2/setup_ec2.sh), [Nginx](deploy/ec2/nginx-omaishort.conf) và [deploy EC2 dùng chung](deploy/ec2/deploy_shared_docker.sh).

Frontend khác origin cần `PUBLIC_WEB_ORIGIN`, `CORS_ORIGINS` và `VITE_API_BASE_URL` theo domain thực tế. Cookie cross-site trên HTTPS dùng `AUTH_COOKIE_SECURE=1`, `AUTH_COOKIE_SAMESITE=none`. Frontend HTTPS cần API HTTPS để tránh mixed content. Workflow [cd-pages](.github/workflows/cd-pages.yml) build **portal mode**. Hostname công khai luôn dùng portal, kể cả khi build nhầm `VITE_WEB_PORTAL_ONLY=0`; frontend này không mở chức năng dựng trên EC2.

### Build Windows Portable

PowerShell, từ thư mục gốc:

```powershell
.\scripts\build_portable_windows.ps1
# Hoặc gắn tài khoản cloud:
.\scripts\build_portable_windows.ps1 -CloudApiUrl 'https://your-worker.workers.dev'
```

Kết quả: `dist/omaishort-win-x64.zip`. Nếu đã cài môi trường dev và build frontend, mở desktop bằng `.\apps\desktop\omaishort.ps1`.

## Kiểm tra và xử lý nhanh

Chạy từ thư mục gốc trên Windows:

```powershell
.\apps\api\.venv\Scripts\python.exe -m pytest -q
node --test apps/cloud/test_worker.mjs
cd apps/web
npm run build
```

Linux dùng `apps/api/.venv/bin/python -m pytest -q`. Build web bao gồm kiểm tra TypeScript; có thể chạy riêng `npx tsc --noEmit` trong `apps/web`.

| Hiện tượng | Kiểm tra |
| --- | --- |
| Không kết nối được database | Đặt `DATABASE_URL` rõ ràng; backend không tự chọn SQLite trong mọi chế độ |
| Studio đợi API hoặc trả 502 | Mở `http://127.0.0.1:8765/health`, kiểm tra `run.py` và cổng proxy |
| Job ở `paused:review` | Duyệt Ảnh + Lời rồi bấm Xuất MP4 |
| Drama chỉ zoom/pan ảnh | Đọc `render/motion.json`, kiểm tra provider I2V và phiên Hub/API key |
| Tạo ảnh thất bại | Xem lỗi job và `/providers`; kiểm tra key, mạng, quota và ảnh tham chiếu |
| Tạo job trả `402` | Kiểm tra credit và thời hạn gói trong Tài khoản |
| Có metadata nhưng máy khác không mở MP4 | D1 đồng bộ metadata; MP4 nằm trên ổ đĩa máy render |

<a id="tai-lieu"></a>

## Cấu trúc repo và tài liệu

| Đường dẫn | Nội dung |
| --- | --- |
| [apps/api](apps/api/) | FastAPI, pipeline, providers, auth, billing, support |
| [apps/web](apps/web/) | React/Vite Studio, portal và landing đa ngôn ngữ |
| [apps/cloud](apps/cloud/) | Worker REST/JWT và D1 |
| [apps/desktop](apps/desktop/) | Launcher Windows |
| [apps/remotion](apps/remotion/) | Preview đọc `timeline.json` |
| [packages/schema](packages/schema/) | Models và hợp đồng chung |
| [prompts](prompts/), [samples](samples/) | Prompt hệ thống và đầu vào mẫu |
| [tests](tests/), [scripts](scripts/) | Kiểm thử, build, deploy và công cụ |

- [Hợp đồng sản phẩm](docs/REQUIREMENTS.md) · [Nghiên cứu](docs/RESEARCH.md) · [Lộ trình](docs/ROADMAP.md)
- [Tài khoản và xác thực](docs/AUTH.md) · [Credit và thanh toán](docs/BILLING.md)
- [Bàn giao, Cloudflare và Desktop](docs/HANDOVER.md) · [Tài liệu học theo chương](docs/course/LO-TRINH.md)
- [Quy ước coding agents](AGENTS.md) · [English README](README_EN.md)

## Giấy phép

Điều khoản đánh giá cá nhân, triển khai thương mại, white-label và liên hệ nằm trong [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).
