# Policy Copilot Frontend

React and Vite client for the existing FastAPI service. No backend changes are required for local development.

## Run locally

Use Node.js 22.12+ (Node.js 24 recommended) and npm. From the repository root:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
```

Set `VITE_RAG_API_KEY` in your local `.env` to the real key configured on the backend. Keep `VITE_API_BASE_URL=/api` for the default backend at `http://127.0.0.1:8000`. Start the backend separately using the repository's backend setup instructions, then:

```powershell
npm run dev
```

Open the URL Vite prints. It chooses another port if the default is occupied. Restart Vite after changing `.env`.

The development proxy forwards `/api/*` to the backend, stripping `/api`. To target another backend, set `VITE_API_BASE_URL` to its absolute HTTP(S) base URL; development requests still pass through the same-origin Vite proxy.

## Authentication and deployment

`VITE_*` variables are embedded in browser JavaScript. The API key is visible to anyone who can access the app; it is not a server-side secret. This minimal client is for a trusted local environment, not multi-user authentication. Never commit `.env` or distribute a build containing a private key to untrusted users.

```powershell
npm run build
npm run preview
```

The build is in `dist/`. Production hosting with `VITE_API_BASE_URL=/api` needs a same-origin reverse proxy forwarding `/api` to FastAPI. Vite's development proxy is not part of the static build. An absolute cross-origin production base URL requires appropriate backend CORS configuration, which this change does not add. Environment changes require rebuilding.

## Actual API contract

- `GET /health` requires no key. It returns `status`, `api`, `ollama`, `model`, and `retrieval_ready`. Online reflects overall health; an unavailable index is reported separately.
- `POST /query` sends `{ "question": "..." }` and `X-API-Key`. Questions are limited to 2,000 characters. Each request is independent; prior chat messages are not sent.
- Successful query responses are SSE, not JSON: `status` (`answered`, `refused`, or `conflict`), `answer_delta` (`text`), zero or more `citation` events, and `complete` (`reason`). The backend validates the answer before streaming it. The frontend displays actual received deltas without simulated typing.
- Citations contain `chunk_id`, `source_filename`, `page_numbers`, and `section_path`. Only returned source/page/section metadata is displayed. There is no document download endpoint or invented source link.
- A stream ending without `complete` is a failure, not a completed answer. Refusal/conflict states are explicit. The frontend does not invent answers.
- `POST /ingest` sends `{ "files": ["example.pdf"] }` with `X-API-Key`. Paths refer to existing PDFs under the backend's configured source directory. This is not a file-upload API. The collapsible ingestion form replaces the active document index after successful processing. It returns document/chunk counts and warnings.

Chat state is kept in memory, not browser storage. Stopping a stream cancels the browser request; it does not guarantee cancellation of server-side model processing. No backend or model requests are made by the synthetic tests.

## Verification

```powershell
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

Unit tests cover the API/SSE contract and failure handling. Browser tests use synthetic mocked endpoints and a test-only key; they never query the document index. Browser screenshots and test artifacts are ignored. No lint task is configured.

To use an already-installed Microsoft Edge instead of downloading Chromium, set `$env:PLAYWRIGHT_CHANNEL="msedge"` before `npm run test:e2e`. The browser suite uses ports 5174 and 18888 for its isolated frontend and synthetic API.
