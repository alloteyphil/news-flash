# Deploy (Phase 4)

> This guide is a placeholder for Phase 4. It captures the intended
> shape of the deployment so production work later has a target.

## Targets

- **Backend** — Railway. Single Postgres + single web service.
- **Frontend** — Vercel. Static build deployed from `frontend/`.

## Backend: Railway

1. Provision a Postgres add-on. Copy the connection string.
2. Create a service from the GitHub repo, root path `/`.
3. Build command: `pip install -r requirements.txt`.
4. Start command:
   `alembic upgrade head && uvicorn backend.main:app --host 0.0.0.0 --port $PORT`.
5. Set environment variables:
   - `DATABASE_URL` (auto-injected by the add-on).
   - `ANTHROPIC_API_KEY`.
   - `SUMMARISER_MODE=anthropic`.
   - `SCHEDULER_ENABLED=true`.
   - `SCHEDULER_TIMEZONE=UTC` (or your local IANA timezone).
   - `SCHEDULER_HOUR=7`.
   - `SCHEDULER_MINUTE=0`.
   - `LOG_LEVEL=INFO`.
   - `CORS_ORIGINS=https://<your-vercel-domain>`.

## Frontend: Vercel

1. Project root: `frontend/`.
2. Build command: `npm run build`.
   (or `pnpm --filter frontend build` when using the workspace root)
3. Output directory: `dist/`.
4. Environment variables:
   - `VITE_API_BASE_URL=https://<your-railway-domain>`.
5. Configure Vercel to rewrite `/api/*` to the backend if you do not
   want to expose the Railway URL to the browser directly.

## Smoke test after deploy

1. `GET /api/health` returns `{"status":"ok"}`.
2. Create a topic via the API.
3. Add an RSS feed.
4. Trigger `POST /api/articles/scrape`.
5. Trigger `POST /api/digest/generate` (Phase 2+).
6. Verify scheduler registration in logs (next run timestamp shown at startup).
7. Open the dashboard URL and confirm the digest renders.

## Rollback

- Railway: redeploy the previous successful build from the dashboard.
- Vercel: promote the previous deployment from the project history.

## Secrets

- Never commit `.env` files. The template lives in `.env.example`.
- `ANTHROPIC_API_KEY` is the only third-party credential the backend
  needs. Rotate it if it ever leaks; the daily digest is happy to use a
  brand-new key with no migration steps.
