# ReadX deployment

Use one web service for the compiled React frontend and the FastAPI API. The site and API share an HTTPS origin so the session cookie works from every browser view. Run ingestion, enrichment, trend refresh, and expired-session cleanup in a separate worker or scheduled job. Both services connect to the same PostgreSQL database.

## Build and configure

The root Dockerfile builds the locked frontend and installs pinned runtime dependencies. Configure the web service with these environment variables.

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | PostgreSQL URL for a dedicated ReadX database. Use `postgresql+psycopg://` and the provider's database TLS settings. |
| `APP_ENV` | `production` |
| `PUBLIC_ORIGIN` | The canonical HTTPS site origin, such as `https://readx.example.com`, without a trailing slash |
| `COOKIE_SECURE` | `true` |
| `FRONTEND_DIST` | `/srv/frontend` in the image. For a local rehearsal, use an absolute path to `frontend/dist`. |
| `PORT` | The hosting platform's allocated web port |
| `FORWARDED_ALLOW_IPS` | Only the platform's trusted proxy IP addresses or networks. Direct HTTPS needs no proxy trust. |
| `GEMINI_API_KEY` | Optional. Set in the worker environment when live AI is ready. |

Keep the runtime database role separate from the migration role when the host permits it. The migration role owns schema changes. The runtime role needs read and write access to the application's tables and usage on its sequences. Keep PostgreSQL reachable only from authorized services.

## Release order

1. Back up the target database and confirm the backup can restore into a separate database.
2. From the backend directory, run `python -m alembic upgrade head` with the migration role before starting the new web and worker versions. Use `python -m alembic check` to detect model drift during development.
3. Start the web service with `python -m app.serve`. Set the host readiness path to `/api/ready`. Use `/api/health` for a process-only check.
4. Use `python -m app.news_jobs --schedule` for a persistent worker, or `python -m app.news_jobs --update-once` from an hourly scheduled job. Run one scheduling mechanism per deployment.
5. Verify the live site before inviting users. Open a deep-linked article, load trends, register a test account, check sign-in and sign-out, change preferences, and save and remove a bookmark. Confirm the browser receives a Secure, HTTP-only session cookie and that a new import appears in worker logs.

The API sends request IDs, logs API routes and response times in production, and rejects cross-origin browser writes. It rate-limits registration and sign-in per client IP using PostgreSQL. Trusted proxy configuration is needed for the web service to see individual client IPs behind a reverse proxy. Use a single canonical hostname for browser traffic and readiness probes.

## Local HTTPS rehearsal

Build the frontend, migrate a separate staging database, and point `FRONTEND_DIST` at the build output. From the backend directory, launch `python -m app.serve` with `READX_BIND_HOST=127.0.0.1`, a free `PORT`, and `READX_TLS_CERT` and `READX_TLS_KEY` pointing to a local certificate and key. Set `PUBLIC_ORIGIN` to the matching HTTPS URL. Use staging data only.

To run Playwright against that built application, set `READX_TEST_BASE_URL` to the HTTPS URL. Set `READX_TEST_ALLOW_SELF_SIGNED=1` only for this local rehearsal. A public deployment should use a trusted certificate.

## Backup and rollback

- Take a PostgreSQL custom-format backup with `pg_dump -Fc`. Restore it with `pg_restore --exit-on-error` into a separate database. Compare the Alembic revision and representative row counts before relying on the backup.
- If a release fails, roll back the web and worker to the last working image. Check compatibility with the applied schema before rolling back code. Restore database backups into a separate instance before redirecting traffic.
- Monitor application errors, readiness failures, scheduler logs, and source freshness. Treat a missing successful worker run as an operational issue even if the website is healthy.

## Day 70 rehearsal results

- The production web command served the compiled frontend and API over loopback HTTPS against the restored staging database.
- The source test database and restored staging database matched at Alembic revision `0007_auth_throttle`, with 166 articles and 201 trend snapshots at restore time.
- Eleven backend tests and eight browser tests passed. Browser checks included a secure session cookie, article deep links, trends, and bookmarks.
- A local smoke benchmark sent 100 API requests across the feed, search, tags, and trends with up to four concurrent requests. All succeeded. Median latency was 72.6 ms and p95 was 138.6 ms on the staging dataset.
- Python and npm dependency audits reported zero known vulnerabilities after the Python runtime and dependency updates.

This release stays on the local machine. The Dockerfile documents the future container build, while the HTTPS rehearsal ran the packaged frontend with the Python web command. Live Gemini remains off until a credential is configured.

## Public hosting

Public launch requires an authorized repository or image registry, a deployment account, a persistent PostgreSQL database, and a worker or job schedule. Render can run the Docker image as a web service. Its free preview services can sleep when idle, and the platform does not offer free background workers. Choose a persistent worker or scheduled job appropriate for the deployment before committing to a public hourly refresh. [Render deployment guide](https://render.com/docs/your-first-deploy) · [Free service limits](https://render.com/docs/free)
