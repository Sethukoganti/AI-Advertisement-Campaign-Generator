# Atelier - AI Advertisement Campaign Generator

Try at this url---https://ai-advertisement-campaign-generator.vercel.app

Atelier turns a product brief into an editable, multi-channel campaign. It includes a React
campaign studio, a FastAPI REST API, MongoDB persistence, FAISS retrieval, a deterministic Python
budget engine, and a Pillow-based poster compositor. The default mock providers run locally without
an AI key.

## Windows setup

### Prerequisites

- Windows 10 or 11
- Python 3.12
- Node.js 20 LTS and npm
- MongoDB Community Server running locally on `mongodb://localhost:27017`

The MongoDB Windows installer can install and start MongoDB as a Windows service. Verify the
service is running before starting the API.

### Configure and start the backend

Run these commands from the repository root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

Edit `backend\.env` and set `JWT_SECRET` to a private random value of at least 32 characters.
MongoDB defaults to the local service. Keep `TEXT_PROVIDER=mock` and
`EMBEDDING_PROVIDER=mock` for a no-key local run.

Start the API in its own PowerShell window:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
sethu-& "C:\Users\kogan\Downloads\AI Ad\AI-Advertisement-Campaign-Generator\backend\.venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --reload

kowshik-.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

The API health check is at <http://localhost:8000/api/v1/health> and interactive OpenAPI docs are
at <http://localhost:8000/api/v1/docs>.

### Configure and start the frontend

In another PowerShell window, from the repository root:

```powershell
Copy-Item frontend\.env.example frontend\.env
npm install --prefix frontend
npm run dev --prefix frontend
```

Open <http://localhost:5173>. Vite proxies `/api` requests to the local API. Registering a new
account creates a private seeded demo campaign.

### Optional AI Providers (Gemini, Groq, Hugging Face)

- Set `TEXT_PROVIDER=gemini` or `TEXT_PROVIDER=groq` (with `TEXT_FALLBACK_PROVIDER=gemini` or `groq`) in `backend\.env`, along with `GEMINI_API_KEY` and/or `GROQ_API_KEY`.
- Supported Groq default model: `llama-3.3-70b-versatile` (configurable via `GROQ_TEXT_MODEL`).
- Image generation is optional (`IMAGE_PROVIDER=huggingface` or `gemini`); the local Pillow compositor always draws the headline and CTA as real text and uses the selected poster theme.

### Creative Tools, Intelligence, Assistant & Observability

- **AI Background Removal**: `POST /api/v1/assets/remove-background` (local `rembg` + `onnxruntime`, transparent/solid/custom PNG, before/after slider in Poster Studio).
- **QR Code Generation**: `POST /api/v1/assets/qr-code` (PNG & SVG export, UTM parameters, logo embedding, contrast/readability check, Poster Studio placement).
- **AI Voiceover Studio**: `POST /api/v1/assets/voiceover` & `GET /api/v1/assets/voiceover/voices` (Edge TTS neural voices with speed/pitch controls and MP3/WAV export).
- **Multilingual Localization**: 15 languages (including Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Urdu, French, Spanish, German, Arabic) with RTL support for Arabic/Urdu and Unicode PDF/poster rendering.
- **Festival Campaign Generator**: Verified calendar dates + user-confirmed dates for lunar/custom occasions.
- **Ad Quality Analyzer**: 10-dimension heuristic scoring, radar chart, and approval-gated AI improvements.
- **Competitor Analysis**: SSRF-protected public URL import, SWOT, and comparison table.
- **A/B Testing Lab**: Real/CSV-imported metrics, zero-safe KPIs (CTR, CPC, CPM, CPA, ROAS, ROI), and two-proportion z-test significance.
- **Conversational AI Assistant**: Campaign-aware streaming sidebar with MongoDB history and confirmation-gated tool execution.
- **Langfuse & Prometheus/Grafana**: Set `LANGFUSE_ENABLED=true` with keys for tracing; Prometheus scrapes `/metrics` and Grafana provisions **Atelier AI Campaign Studio — System Observability**.

### Docker Compose & Monitoring Stack

```powershell
docker compose up -d --build
```

- Frontend (dev): <http://localhost:5173>
- Backend API & Swagger: <http://localhost:8000/api/v1/docs>
- Prometheus (localhost-bound): <http://127.0.0.1:9090>
- Grafana (localhost-bound): <http://127.0.0.1:3000> (default user `admin`, password from `GRAFANA_ADMIN_PASSWORD`)

## Verification

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend\pytest.ini backend\tests
npm run build --prefix frontend
```

The backend tests use in-memory Mongo-compatible fixtures and mock providers; no external AI
service is called by the test suite.

## Campaign exports

The report preview is available at `/report/{campaign_id}`. PDF export embeds a TrueType font
containing the Indian rupee glyph. ZIP export includes the PDF, complete campaign JSON, calendar
CSV and ICS, every campaign-linked uploaded image, and a rendered PNG for each generated poster.
Export lookups are scoped to the authenticated user. WhatsApp is click-to-share only; Atelier does
not bulk-send email or messages.

## Phase 8 feature audit

Audit of the 17 acceptance criteria against the implementation:

|   # | Feature            | Result | Acceptance evidence                                                                                                                                                   |
| --: | ------------------ | :----: | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
|   1 | Product input      |  PASS  | Wizard captures name, category, description, features, price, USP, and website; `ProductBrief` validates and stores the brief.                                        |
|   2 | Uploads            |  PASS  | Magic-byte validation, byte limit, image re-encoding without metadata, crop preview, extracted logo colors, and optional poster accent selection.                     |
|   3 | Audience           |  PASS  | Age-group choices plus custom interest/category/location fields; strategy schema requires 2-3 personas.                                                               |
|   4 | Slogans            |  PASS  | Copy schema requires at least 10 slogans; favorites are saved to campaign and brand memory.                                                                           |
|   5 | Descriptions       |  PASS  | Short, medium, long, and promotional copy are generated and included in Studio and report.                                                                            |
|   6 | Variations         |  PASS  | Copy schema requires at least 3 angles; Studio compares each angle side by side.                                                                                      |
|   7 | Posters            |  PASS  | Six themes, four aspect ratios, actual uploaded product/logo previews and renders, drag repositioning, real text layers, PNG export, and written visual concepts.     |
|   8 | Social             |  PASS  | Instagram, Facebook, LinkedIn, and X drafts; platform-specific character validation, hashtag counts, counters, and phone/desktop feed previews.                       |
|   9 | Email and WhatsApp |  PASS  | Subject options, plain-text and HTML email, WhatsApp drafts, and explicit click-to-share links; no bulk-send path.                                                    |
|  10 | Video scripts      |  PASS  | 15s, 30s, and 60s scripts are required; schema validation rejects scene totals that do not equal their target.                                                        |
|  11 | Channels           |  PASS  | Ranked channel recommendations include rationale and format, generated from objective, audience, and budget context.                                                  |
|  12 | Calendar           |  PASS  | Date-grid month and week views, drag-to-reschedule with saved changes, CSV export, and ICS export.                                                                    |
|  13 | Strategy           |  PASS  | Per-persona strategy recommendations are generated and shown beside persona profiles.                                                                                 |
|  14 | Budget             |  PASS  | Python computes channel and phase allocations; sliders redistribute exact 100% totals; estimate ranges and assumptions are labelled.                                  |
|  15 | Tones              |  PASS  | Brief-level tone plus independent tone selectors for creative sections and social, email, and WhatsApp regeneration.                                                  |
|  16 | Preview            |  PASS  | Poster compositor and phone/desktop platform mockups are shown before export/copy actions; report preview precedes PDF/ZIP downloads.                                 |
|  17 | Report             |  PASS  | Complete report preview and PDF sections cover summary, audience, strategy, creatives, channels, calendar, budget, risks, and KPIs; ZIP includes all campaign assets. |

### Key automated checks

- Upload type, image metadata processing, dominant-color extraction, and asset ownership are tested
  in `backend/tests/test_assets_and_campaigns.py`.
- Budget totals and phase allocations are tested in `backend/tests/test_budget_engine.py`.
- Social character caps and exact video durations are tested in
  `backend/tests/test_generation_schema.py`.
- FAISS user isolation and a complete mock generation run are tested in
  `backend/tests/test_pipeline_and_faiss.py`.
- PDF font embedding and full ZIP contents are tested in `backend/tests/test_report_exports.py`.
- Authentication and seeded demo campaign behavior are covered by
  `backend/tests/test_auth.py`.

## Project layout

```text
frontend/src/       React app, pages, campaign features, UI, and styles
backend/app/        FastAPI routes, schemas, providers, retrieval, services, and workers
backend/tests/      API, schema, budget, retrieval, pipeline, and export tests
backend/app/prompts/ Versioned generation prompts
```

Generated uploads and FAISS indexes are stored under `backend/data/`.
