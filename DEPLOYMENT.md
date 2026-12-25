# Deployment and configuration

## Current layout

| Part | Source | Where it runs |
| --- | --- | --- |
| API | `ai-horizon-python/ai-horizon-python/` in this repository | FastAPI and Uvicorn on a self-managed Debian Linux server, behind Caddy for HTTPS |
| Database | `src/api/db.py` | PostgreSQL on the same server; a JSON file is used when no database is set |
| Document search | Gemini File Search | Three stores: framework tasks, evidence, and learning resources |
| Website | Separate private repository (Next.js) | The same server: [aihorizonproject.com](https://www.aihorizonproject.com/) |

The project ran on Railway and Vercel until November 2026. The `railway.toml`, `nixpacks.toml`, `Procfile`, and `RAILWAY_DEPLOY.md` files are left over from that setup.

## Environment settings

| Variables | Purpose |
| --- | --- |
| `GEMINI_API_KEY`, optional `_2` and `_3` | Access to the AI model |
| `DATABASE_URL` | PostgreSQL connection. Leave it empty locally to use the JSON file |
| `DCWF_STORE_NAME`, `EVIDENCE_STORE_NAME`, `RESOURCES_STORE_NAME` | Gemini File Search stores |
| `ADMIN_API_KEY` | Key for the protected administration routes |
| `ENABLE_API_DOCS` | Set to `1` to turn on the interactive pages at `/docs`. Off by default |
| `WEBSHARE_PROXY_USERNAME` and `WEBSHARE_PROXY_PASSWORD`, or `YT_PROXY_URL` | Optional proxy for video captions |
| `YT_GEMINI_FALLBACK` | Uses Gemini to transcribe a video when captions are not available |
| `LOG_LEVEL` | How much the server logs |

[.env.example](ai-horizon-python/ai-horizon-python/.env.example) has a starting file. Keep `.env` files and logins out of Git.

## API routes

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Shows that the service is up. The configuration summary needs the admin key |
| GET | `/api/stats` | Collection counts |
| POST | `/api/chat` | Ask the assistant |
| GET or POST | `/api/search` | Search evidence and task links |
| POST | `/api/submit` | Submit a link for classification |
| POST | `/api/upload` | Upload a document |
| GET | `/api/evidence/artifact/{artifact_id}` | One piece of evidence |
| GET | `/api/evidence/{task_id}` | Evidence for one task |
| GET | `/api/roles` | Job roles |
| GET | `/api/resources` | Learning resources |
| GET | `/api/skills` | Skills by role |
| GET | `/api/file-stores/stats` | Document store details (admin key) |

`/` serves the earlier website version that ships with this repository.

## Check an installation

1. From the backend directory, run `python -m pytest tests/ -q`. The tests need no key and no network.
2. Start the server and open `/api/health` and `/api/stats`.
3. Preview the feed reader with `python -m src.ingestion.run --dry-run --limit 5`. It reads the public feeds but saves nothing.
