# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python-based speech transcription tool project using uv for dependency management and Python 3.13.

## Development Environment

- **Python Version**: 3.13 (specified in `.python-version`)
- **Package Manager**: uv
- **Virtual Environment**: Managed by uv in `.venv/`

## Common Commands

### Package Management
```bash
# Install dependencies
uv sync

# Add a new dependency
uv add <package>

# Add a development dependency  
uv add --dev <package>

# Run Python scripts
uv run python <script.py>

# Run Python modules
uv run -m <module>
```

### Development Workflow
```bash
# Activate virtual environment (if needed outside uv run)
source .venv/bin/activate

# Run tests (when implemented)
uv run -m pytest

# Install project in development mode
uv sync --dev
```

## Project Status

**Current Phase: OpenAI Integration Complete** ✅

### Backend Status: ✅ COMPLETE
- FastAPI application running successfully on http://localhost:8100
- PostgreSQL database connected and migrations applied
- All 8 database models created (users, projects, audio_files, etc.)
- SQLAdmin interface working at `/admin`
- PostgreSQL binary storage configured (no S3 needed)
- **OpenAI integration fully implemented** with real API calls
- Dependencies: OpenAI SDK installed with uv
- Configuration: Multiple OpenAI keys configured in .env
- Deployment: Zeabur configuration ready for GitHub auto-deploy

### Frontend Status: ✅ COMPLETE (MVP)
- ✅ Vue 3 + TypeScript setup with Vite running on http://localhost:5173
- ✅ Tailwind CSS + DaisyUI styling framework
- ✅ Vue Router with 3 main routes (Home, Transcribe, Results)
- ✅ Pinia state management for transcription workflow
- ✅ Responsive design with dark/light theme toggle
- ✅ File upload with drag & drop support
- ✅ Progress tracking UI with chunked processing visualization
- ✅ Audio analysis and waveform placeholder
- ✅ Transcription results view with segment navigation
- ✅ AI summary and action items display
- ✅ Export functionality (TXT/Markdown)
- ✅ Backend API integration **WORKING** (proxy configured: /api → :8100)
- ✅ **Real OpenAI transcription and summary integration**
- ✅ Server-Sent Events (SSE) for real-time transcription progress
- ✅ Complete workflow: Upload → Analysis → Real Transcription → Real Summary → Export

### OpenAI Integration Status: ✅ COMPLETE
- ✅ **Real Transcription**: gpt-4o-transcribe with smart chunking (<24MB, <1340s)
- ✅ **Real Summary**: gpt-5-nano with minimal reasoning + low verbosity
- ✅ **Modular Architecture**: Separate OpenAI and Audio Processing services
- ✅ **Smart Audio Processing**: ffmpeg conversion, chunking with 2s overlap
- ✅ **Context-Aware Processing**: Context prompting between chunks
- ✅ **Streaming Progress**: Real SSE updates during transcription
- ✅ **Automatic Cleanup**: Temporary file management
- ✅ **Error Handling**: Robust error handling with retries

### Development Servers
- **Backend**: http://localhost:8100 (FastAPI + PostgreSQL)
- **Frontend**: http://localhost:5173 (Vue 3 + Vite)
- **Admin**: http://localhost:8100/admin (SQLAdmin)
- **API Docs**: http://localhost:8100/docs (Swagger UI)

### Project Architecture (Monorepo)
```
speech-transcribe-tool/
├── app/                 # ✅ FastAPI backend (COMPLETE + OpenAI)
│   ├── api/            # ✅ API routers with real OpenAI integration
│   ├── core/           # ✅ Config, database
│   ├── models/         # ✅ SQLAlchemy models
│   ├── services/       # ✅ Business logic services
│   │   ├── storage.py          # PostgreSQL file storage
│   │   ├── openai_service.py   # 🆕 Real OpenAI API integration
│   │   └── audio_processing.py # 🆕 Smart chunking & ffmpeg
│   └── admin/          # ✅ SQLAdmin views
├── web/                 # ✅ Vue.js frontend (COMPLETE)
├── alembic/            # ✅ Database migrations
├── infra/              # ✅ Docker, Zeabur configs
└── docs/               # ✅ Deployment guides
```

語音轉錄 App（MVP）— 開發規格書

Tech stack：Vue 3 (Vite) + Tailwind/DaisyUI + Wavesurfer.js（前端）｜FastAPI（後端）｜PostgreSQL + SQLAlchemy + SQLAdmin（資料庫與後台）｜**PostgreSQL 二進制儲存**（音檔與中繼檔，不需 S3）｜Google OAuth（登入）｜OpenAI：**gpt-4o-transcribe**（檔案分塊轉錄，串流回推）＋ **gpt-5-nano**（minimal reasoning + low verbosity 串流摘要/資訊抽取）

⸻

1. TL;DR（請先讀）
	•	只做 「檔案上傳模式」（MVP），不做即時麥克風 streaming。
	•	中繼格式 = WAV 16kHz/mono PCM（不要 MP3）。
	•	靜音處理 = 標註（annotation），不刪音。
	•	OpenAI 單請求音長上限 1400s：切成 ≤1340s 並 +2s overlap，分塊 async 處理，最後合併（重疊去重）。
	•	匯出（MVP）：TXT / Markdown。
	•	會員 vs 非會員：在 SQLAdmin 顯示並可篩選。
	•	監控儀表：記錄每用戶「轉錄次數、平均音長、token 用量」，不存轉錄文本於 usage 表。
	•	前端框架：Vue + DaisyUI，以 SSE 顯示「分塊處理進度 → 合併 → 串流摘要」。

⸻

1. 產品目標與非目標

1.1 目標（MVP）
	•	使用者可上傳音檔 → 系統分析/轉檔/切塊 → OpenAI STT 分塊轉錄 → 合併 → 串流摘要 → 匯出 TXT/MD。
	•	支援格式：MP3、M4A、MP4、MPEG、MPGA、WAV、WEBM（上傳後一律轉 WAV 16k/mono 作中繼）。
	•	SQLAdmin：使用者清單（可標註會員）、專案/音檔/轉錄/摘要檢視、用量彙總檢視。
	•	監控儀表（基本）：每用戶每日的轉錄次數、總秒數、平均秒數、摘要 token。

1.2 非目標（MVP 不做）
	•	不做即時麥克風 Realtime streaming。
	•	不做 SRT/VTT/JSON 匯出（後續版本再加）。
	•	不做多租戶計費；僅做基本會員分流與配額欄位。

⸻

2. 使用流程（User Flow）
	1.	上傳頁：拖放/選檔 → 顯示「支援格式、最大大小（前端先限制 25MB，可調）」。
	2.	上傳完成 → 後端 ffprobe 分析（大小、時長、取樣率、聲道、格式、粗略 SNR）→ 前端顯示分析卡片＋波形。
	3.	轉檔成 WAV 16k/mono、靜音標註（不剪）、（可選）正規化（loudnorm I=-16 LUFS, TP=-3dB）。
	4.	依 1400s 上限切塊（≤1340s，overlap 2s）→ async 併發呼叫 STT → 以 SSE 回推每塊進度/完成事件。
	5.	合併 segments（重疊去重，時間碼平移）→ 產生完整轉錄。
	6.	觸發 gpt-5-nano 串流摘要（SSE），同時可顯示 JSON 抽取（關鍵字、action items）。
	7.	匯出 TXT／Markdown。
	8.	用量寫入 usage_events（只存數字，不存文本）。

⸻

3. 系統架構

flowchart LR
A[Frontend (Vue + DaisyUI + Wavesurfer)] -->|Upload| B[FastAPI]
B -->|store original| S3[(S3 Storage)]
B -->|ffprobe/ffmpeg| P[Audio Pipeline: analyse->convert->annotate]
B -->|chunk & async| Q[Transcribe Worker]
Q -->|call STT: gpt-4o-mini-transcribe| OAI[(OpenAI)]
Q -->|segments| DB[(PostgreSQL)]
B -->|SSE progress| A
B -->|merge segments| DB
B -->|stream summary: gpt-5-nano| OAI
B -->|SSE summary| A
A -->|Export TXT/MD| B
SQLAdmin --> DB
Monitor[Usage Dashboard] --> DB


⸻

4. 專案目錄建議

/app
  /api               # FastAPI routers
  /core              # settings, db, security, logging
  /models            # SQLAlchemy models
  /services          # audio, chunks, transcribe, summary, export
  /workers           # async tasks (可先用 BackgroundTasks，之後 Celery)
  /admin             # SQLAdmin views
  /tests
/web                 # Vue (Vite) + Tailwind/DaisyUI + Wavesurfer
infra/               # docker-compose, nginx, migrations, Makefile


⸻

5. 環境變數（.env）

# FastAPI
APP_ENV=dev
SECRET_KEY=...

# DB
DATABASE_URL=postgresql+psycopg://user:pass@host:5432/db

# Storage (S3-compatible)
S3_ENDPOINT=...
S3_BUCKET=...
S3_ACCESS_KEY=...
S3_SECRET_KEY=...
S3_REGION=...

# Google OAuth
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
OAUTH_REDIRECT_URL=https://your.app/api/auth/google/callback

# OpenAI
OPENAI_API_KEY=...

# Limits
MAX_UPLOAD_MB=200
OPENAI_MAX_SEC=1400
CHUNK_TARGET_SEC=1340
CHUNK_OVERLAP_SEC=2


⸻

6. 資料庫結構（DDL）

-- users
CREATE TABLE users (
  id UUID PRIMARY KEY,
  email TEXT UNIQUE NOT NULL,
  name TEXT,
  avatar_url TEXT,
  is_member BOOLEAN DEFAULT FALSE,
  plan TEXT,                 -- 'free','pro','team'
  member_since TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- oauth accounts
CREATE TABLE oauth_accounts (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  provider TEXT NOT NULL,          -- 'google'
  provider_uid TEXT NOT NULL,
  access_token TEXT,
  refresh_token TEXT,
  expires_at TIMESTAMPTZ
);

-- projects
CREATE TABLE projects (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  name TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- audio files
CREATE TABLE audio_files (
  id UUID PRIMARY KEY,
  project_id UUID REFERENCES projects(id),
  user_id UUID REFERENCES users(id),
  original_url TEXT NOT NULL,
  duration_sec NUMERIC,
  original_format TEXT,
  sample_rate INT,
  channels INT,
  size_bytes BIGINT,
  quality_score NUMERIC,           -- 0~10 粗略品質
  created_at TIMESTAMPTZ DEFAULT now()
);

-- audio versions (converted/annotated/normalized)
CREATE TABLE audio_versions (
  id UUID PRIMARY KEY,
  audio_id UUID REFERENCES audio_files(id) ON DELETE CASCADE,
  stage TEXT NOT NULL,             -- 'converted','silence_annotated','normalized'
  url TEXT NOT NULL,
  info JSONB,                      -- 參數記錄與靜音標註
  created_at TIMESTAMPTZ DEFAULT now()
);

-- transcriptions
CREATE TABLE transcriptions (
  id UUID PRIMARY KEY,
  audio_id UUID REFERENCES audio_files(id),
  model TEXT,
  language TEXT,
  text TEXT,                       -- 合併後完整文本
  tokens INT,
  segments JSONB,                  -- [{start,end,text,confidence,words:[{w,ts,te}]}]
  created_at TIMESTAMPTZ DEFAULT now()
);

-- summaries
CREATE TABLE summaries (
  id UUID PRIMARY KEY,
  transcription_id UUID REFERENCES transcriptions(id) ON DELETE CASCADE,
  model TEXT,
  summary_md TEXT,
  extract_json JSONB,              -- 機器可用結構
  created_at TIMESTAMPTZ DEFAULT now()
);

-- usage events (不存文本)
CREATE TABLE usage_events (
  id BIGSERIAL PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  kind TEXT NOT NULL,              -- 'upload','transcribe','summary'
  audio_id UUID,
  chunk_index INT,
  input_seconds NUMERIC,
  output_tokens INT,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- daily rollup (物化視圖，部署後建立 refresh job)
CREATE MATERIALIZED VIEW usage_daily AS
SELECT
  user_id,
  date_trunc('day', created_at) AS day,
  count(*) FILTER (WHERE kind='transcribe') AS transcribe_calls,
  sum(input_seconds) FILTER (WHERE kind='transcribe') AS transcribe_seconds,
  avg(input_seconds) FILTER (WHERE kind='transcribe') AS avg_transcribe_seconds,
  sum(output_tokens) AS total_output_tokens
FROM usage_events
GROUP BY user_id, date_trunc('day', created_at);


⸻

7. API 合約（FastAPI）

7.1 上傳
	•	POST /api/upload（multipart）
	•	body: file
	•	resp: { audio_id, project_id, original_url }

若改前端直傳 S3，則：POST /api/upload/start 取 presigned-url，傳完再 POST /api/upload/finish。

7.2 分析
	•	POST /api/audio/analyze
	•	body: { audio_id }
	•	resp: { duration_sec, format, sample_rate, channels, size_bytes, quality_score }

7.3 準備（轉檔/靜音標註/（可選）正規化）
	•	POST /api/audio/prepare
	•	body: { audio_id, do_normalize: bool }
	•	resp: { converted_version_id, silence_version_id, normalized_version_id? }

7.4 轉錄（分塊）
	•	POST /api/transcribe/chunked
	•	body: { audio_id }
	•	resp（即刻）: { job_id }
	•	GET /api/transcribe/progress?job_id=（SSE）
	•	event：chunk_started, chunk_done（含 chunk_index, seconds, segments_count）, merge_started, merge_done, error
	•	完成後會在 DB 產生 transcriptions 一筆。

7.5 摘要（串流）
	•	POST /api/summary/stream（SSE）
	•	body: { transcription_id, instructions? }
	•	stream data：type: 'md' | 'json', payload
	•	完成後在 DB 產生 summaries 一筆。

7.6 匯出
	•	GET /api/exports/:transcription_id?fmt=txt|md

⸻

8. 音訊處理規格
	•	探勘：ffprobe 取 codec/container/sr/ch/bitrate/duration，計算品質分數（簡化：RMS/Peak/SNR 估算映射 0–10）。
	•	轉檔：

ffmpeg -i INPUT -ac 1 -ar 16000 -c:a pcm_s16le OUTPUT.wav


	•	靜音標註（不裁切）：

ffmpeg -i OUTPUT.wav -af silencedetect=n=-40dB:d=0.4 -f null -

解析 log 產生 JSON：[{start, end}]，寫入 audio_versions.info.silences。

	•	正規化（可選）：

ffmpeg -i OUTPUT.wav -af loudnorm=I=-16:TP=-3:LRA=11 NORMALIZED.wav



⸻

9. 分塊規則與合併

9.1 切塊演算法
	•	參數：target=1340s、overlap=2s、max_api=1400s。
	•	生成區間：[(0, 1342), (1340, 2682), ...]（最後一塊不足則到尾端）。
	•	Pseudocode：

def chunk_ranges(duration, target=1340, overlap=2):
    r, s = [], 0
    while s < duration:
        e = min(s + target + overlap, duration)
        r.append((s, e))
        s += target
    return r

9.2 轉錄呼叫
	•	每塊送 gpt-4o-mini-transcribe（以 WAV 16k/mono）。
	•	回得 segments：[{start,end,text,confidence,words:[{w, ts, te}]}]。
	•	使用 async 併發（上限可由環境變數控制）。

9.3 合併
	•	第二塊起：將所有 start/end/words.ts/te 加上 (prev_end - overlap)。
	•	重疊去重：若上一塊最後一句 與 下一塊第一句 文本相似度 > 0.9（可用 Levenshtein ratio），移除其中一端重複句。
	•	產生統一 segments 與 text（串接各句）。

⸻

10. OpenAI 互動規格

10.1 STT（分塊）
	•	model: gpt-4o-mini-transcribe
	•	請求：檔案音訊（WAV 16k/mono），附 prompt（可為空），建議 temperature=0。
	•	回傳：逐句（或逐段）結果，最好含字級時間碼（若模型支援）。
	•	錯誤：長度溢出、格式錯誤、429/5xx → 針對塊級 最多重試 2 次。

10.2 摘要/抽取（SSE）
	•	model: gpt-5-nano
	•	輸入：完整 text + 可選 instructions。
	•	輸出雙路：
	•	MD：可讀摘要（章節、bullet、引文）。
	•	JSON（schema 規範如下）：

{
  "topics": ["..."],
  "action_items": [{"who":"", "what":"", "due": null, "ref":[[10.5,18.3]]}],
  "entities": {"people":[], "orgs":[], "places":[], "terms":[]},
  "highlights": [{"quote":"", "ref":[[35.2,40.7]]}],
  "chapters": [{"title":"", "ref":[[0,120]]}]
}


	•	token 用量：若 API 提供用量欄位則寫入 usage_events.output_tokens；否則保留 NULL。

⸻

11. 前端 UI（Vue + DaisyUI）

11.1 元件
	•	UploadDropzone.vue：拖放/選檔、限制格式與大小、顯示上傳進度。
	•	AnalysisCards.vue：檔案大小、時長、格式、品質評分卡片。
	•	WaveformPlayer.vue：Wavesurfer.js、霓虹游標（CSS box-shadow）、播放/暫停、速度、音量、AB Loop。
	•	ProgressSteps.vue：步驟「上傳 → 分析 → 轉檔 → 分塊 → 轉錄 → 合併 → 摘要 → 匯出」。
	•	TranscriptPane.vue：逐句列表（hover 高亮波形，點擊跳轉）。
	•	SummaryPane.vue：SSE 串流 Markdown；完成後顯示 JSON extract。

11.2 狀態管理（Pinia）

type JobState = {
  audioId: string;
  status: 'idle'|'analyzing'|'preparing'|'chunking'|'transcribing'|'merging'|'summarizing'|'done'|'error';
  chunks: {index:number, status:'queued'|'running'|'done'|'error', seconds:number}[];
  progress: number; // 0~100
  summaryMd: string;
  extractJson: any;
}

11.3 SSE
	•	/api/transcribe/progress：逐事件更新 chunks 與 progress。
	•	/api/summary/stream：type='md' 時 append Markdown；type='json' 時覆寫 extractJson。

⸻

12. SQLAdmin 設定
	•	ModelViews：
	•	User：欄位 email, name, is_member, plan, member_since, created_at（允許編輯 is_member/plan）。
	•	Project, AudioFile, AudioVersion, Transcription, Summary：可檢視/刪除；不在這裡顯示 usage 文本。
	•	UsageDaily（唯讀）：篩選 user_id、顯示 transcribe_calls, transcribe_seconds, avg_transcribe_seconds, total_output_tokens。
	•	權限：僅管理者可進入 /admin。

⸻

13. 監控儀表（SQL 範例查詢）
	•	「近 7 日每用戶統計」

SELECT user_id,
       sum(transcribe_calls) AS calls,
       sum(transcribe_seconds) AS seconds,
       round(avg(avg_transcribe_seconds)) AS avg_sec,
       sum(total_output_tokens) AS out_tokens
FROM usage_daily
WHERE day >= now()::date - interval '7 days'
GROUP BY user_id
ORDER BY seconds DESC;

	•	「今日整體」

SELECT
  sum(transcribe_calls) AS calls,
  sum(transcribe_seconds) AS seconds,
  avg(avg_transcribe_seconds) AS avg_sec,
  sum(total_output_tokens) AS tokens
FROM usage_daily
WHERE day = date_trunc('day', now());


⸻

14. 配額與等級（MVP）
	•	Free：單檔秒數 ≤ 600s；每日總秒數 ≤ 1800s；一次任務併發 = 1；匯出限 TXT/MD。
	•	Member：單檔秒數 ≤ 2 小時；每日總秒數較高；併發 = 3。
	•	Rate-limit：在 /api/transcribe/chunked 前置以 Redis 計數器實作（可留 TODO，MVP 可先不做）。

⸻

15. 安全與隱私
	•	所有音檔放 S3，以 user_id/project_id 分層；下載需簽名 URL。
	•	支援「刪除專案」：同時刪 DB 與 S3 檔案。
	•	usage_events 不存任何文本，只存秒數/次數/tokens。
	•	OpenAI 金鑰只在後端使用，不暴露到前端。

⸻

16. 錯誤處理與重試
	•	切塊轉錄：單塊最多 重試 2 次（429/5xx/backoff）。
	•	SSE：遇錯誤事件 error，前端 UI 顯示可重試的「重新處理該塊」按鈕。
	•	合併階段若有缺塊，標記為「⚠️ 缺失」並允許後續重跑單塊。

⸻

17. 匯出規格（MVP）
	•	TXT：按 segments 時序串接文本（重疊去重後）。
	•	Markdown：
	•	標題：檔名 & 時長
	•	「音訊分析」區塊（格式/取樣/聲道/品質分數）
	•	內文：每段（可依靜音標註或每 10–20 秒）以段落呈現
	•	API：GET /api/exports/:transcription_id?fmt=txt|md

⸻

18. 交付標準（Acceptance Criteria）
	•	✅ 可上傳支援列表中的音檔並顯示分析卡片與波形。
	•	✅ 轉檔為 WAV 16k/mono，靜音標註（不刪音）。
	•	✅ 依 1340s 切塊、+2s overlap，分塊轉錄成功並 SSE 呈現進度。
	•	✅ 合併段落與時間碼、完成全文。
	•	✅ gpt-5-nano 串流摘要（MD + JSON extract），前端即時出現。
	•	✅ 可下載 TXT/MD。
	•	✅ SQLAdmin：能看到會員/非會員與每日用量彙總。
	•	✅ usage_events 記錄數字、不含文本。
	•	✅ README 有啟動說明（含 .env、DB migration、開發啟動指令）。

⸻

19. 關鍵程式骨架（僅示意）

19.1 切塊

def chunk_ranges(duration, target=1340, overlap=2):
    r, s = [], 0
    while s < duration:
        e = min(s + target + overlap, duration)
        r.append((s, e))
        s += target
    return r

19.2 轉錄工作（每塊）

async def transcribe_chunk(wav_path, start, end, index):
    # ffmpeg 裁剪到 temp_wav
    # 呼叫 OpenAI STT（stream=False，後端自行 SSE 回推進度即可）
    # 解析為 segments，回寫 DB
    # 寫 usage_events(kind='transcribe', input_seconds=end-start)

19.3 摘要（SSE）

async def stream_summary(transcription_text, instructions=None):
    # 呼叫 gpt-5-nano 串流
    # 逐步 yield {'type':'md','payload': '...'} or {'type':'json','payload': {...}}
    # 完成後記 usage_events(kind='summary', output_tokens=...)


⸻

20. 前端重點樣式（霓虹游標）

.wavesurfer-cursor::after{
  content:'';
  position:absolute; top:0; bottom:0; width:2px; left:-1px;
  box-shadow: 0 0 8px #ff2bd6, 0 0 16px #ffea00;
  background: linear-gradient(#ffea00,#ff2bd6);
}


⸻

21. 後續 Roadmap（非 MVP）
	•	SRT/VTT/JSON 匯出
	•	說話者分離（diarization）與多語翻譯
	•	前端即時錄音 streaming 模式
	•	任務佇列（Celery + Redis）與水平擴展
	•	Rate-limit & 計費
	•	專案分享/團隊角色

⸻

22. 開發啟動指引（README 摘要）
	1.	建立 .env（見 §5）。
	2.	啟 DB + S3（可用 docker-compose 的 Postgres/MinIO）。
	3.	alembic upgrade head 建表。
	4.	啟動後端：uvicorn app.main:app --reload。
	5.	啟動前端：cd web && pnpm dev。
	6.	登入 Google → 建一個專案 → 上傳音檔 → 等待處理進度（SSE）→ 下載 TXT/MD。

⸻

23. 提醒（開發者注意）
	•	別用 MP3 當中繼；轉成 WAV 16k/mono。
	•	靜音只做標註，不要裁切，以免時間碼對齊亂掉。
	•	分塊 overlap 是必要的；合併要做重疊區相似度去重。
	•	usage_events 僅存數字，不要把文本、片段、摘要寫入這張表。
	•	OpenAI API 失敗要有重試與錯誤事件回推。

⸻

以上為完整 MVP 規格。請依本文件建立後端 API、DB 模型、SQLAdmin 視圖、前端頁面與 SSE 串流，確保 Acceptance Criteria 全數達成。