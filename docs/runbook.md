# Runbook

A short list of common failure modes and how to recover.

## Health checks

- `GET /api/health` — should return `{"status":"ok"}` in well under a
  second. If it stalls, the database connection is the most likely
  suspect (connection pool exhausted, network blip, Postgres down).
- `GET /api/topics` — sanity-checks that a database read works without
  any auth or external dependencies.

## "The dashboard is empty"

1. Check that articles exist: `GET /api/articles?limit=5`.
2. If empty, run `POST /api/articles/scrape` and re-check.
3. If articles exist but no digest, look at the latest digest run logs
   for summariser errors.

## "Scraper returns zero ingested every time"

- Confirm at least one feed exists: `GET /api/feeds`.
- Check the backend logs for `Failed to fetch feed` warnings — the URL
  may be unreachable or returning HTML instead of XML.
- Test the URL with `curl` to rule out a transport-level issue.

## "Summariser is producing garbage"

(Phase 2+ only.)

1. Check the raw model response in the logs — is it valid JSON?
2. If the model is wrapping output in markdown fences, the prompt is
   the problem. Tighten the "no markdown, no preamble" guardrails in
   [prompting.md](prompting.md).
3. If the model is hallucinating facts, lower the cluster size or
   switch to the prompt-chaining strategy described in
   [ai-pipeline.md](ai-pipeline.md).

## "Migrations fail on deploy"

- Always run `alembic upgrade head` locally before deploying.
- If a migration fails halfway through, the safest recovery is to
  restore from the most recent backup and re-run the failing
  migration locally to debug.
- Never edit a migration file that has already been applied to
  production. Add a new migration that fixes the problem instead.

## "APScheduler never runs the daily job"

(Phase 4+ only.)

- Confirm the backend process is actually running — Railway will pause
  free-tier services after inactivity.
- Confirm scheduler is enabled in env:
  - `SCHEDULER_ENABLED=true`
  - valid `SCHEDULER_TIMEZONE`
  - expected `SCHEDULER_HOUR` / `SCHEDULER_MINUTE`
- On startup, verify logs include scheduler next-run timestamp.
- The scheduler runs in-process, so a restart resets the next-run
  time. Manual generation via `POST /api/digest/generate` is always
  available as a fallback.

## "Digest history endpoint looks empty"

1. Run `POST /api/digest/generate` manually and confirm success.
2. Check `GET /api/digest/latest` to ensure at least one digest exists.
3. Check `GET /api/digest/history?limit=20&offset=0`; if still empty,
   inspect DB rows in `digests` and `digest_items`.

## Emergency stops

- To pause ingestion: delete every feed (`DELETE /api/feeds/{id}`) or
  flip the scheduler off via configuration in Phase 4.
- To wipe the digest history without losing topics/feeds: delete from
  `digest_items` and `digests` directly. Topics, feeds, and articles
  are unaffected.
