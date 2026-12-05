# ReadX API and data plan

The authentication, news, discovery, and trend routes are implemented. Later contracts are proposed and can be refined with their feature implementation.

| Status | Method and route | Purpose |
| --- | --- | --- |
| Implemented | `GET /api/health` | Confirm the API responds |
| Implemented | `POST /api/auth/register` | Create an account from an email and password |
| Implemented | `POST /api/auth/login` | Verify credentials and set the session cookie |
| Implemented | `GET /api/auth/me` | Return the signed-in account, or 401 |
| Implemented | `POST /api/auth/logout` | Revoke the session and clear the cookie |
| Implemented | `GET /api/articles` | Search titles, publishers, and tags with `q`, and combine search with topic, technology, and publisher filters |
| Implemented | `GET /api/sources` | List enabled sources that can be used as filters |
| Implemented | `GET /api/tags` | List topic and technology catalog entries |
| Implemented | `GET /api/me/preferences`, `PUT /api/me/preferences` | Read or replace the signed-in account's followed topics and technologies using `tag_ids` |
| Implemented | `GET /api/me/feed` | Rank articles by the number of followed tags they match, with recency as a tiebreaker |
| Implemented | `GET /api/articles/{id}` | Return article metadata, tags, source URL, available publisher feed text, and cached enrichment |
| Implemented | `GET /api/trends`, `GET /api/trends/{slug}` | Report ranked coverage and daily history by topic or technology over 7, 14, or 30 complete UTC days |
| Implemented | `GET /api/me/bookmarks`, `GET /api/me/bookmarks/{article_id}`, `PUT /api/me/bookmarks/{article_id}`, `DELETE /api/me/bookmarks/{article_id}` | List, check, save, and remove bookmarks for the signed-in account |

## Data and job rules

| Area | Rule |
| --- | --- |
| Article identity | Use a unique canonical URL. Link each article to a source record and preserve its original publisher link. |
| Ordering | Use publication time where available, a stable secondary key, and a bounded page size. |
| User data | Authorize preferences and bookmarks using the active session. Enforce unique account–tag and account–article pairs. |
| Article tags | Use a unique article–tag pair so reprocessing does not create duplicate tags. |
| Cached AI results | Keep enrichment separate from publisher metadata. Record generation time and model and reuse a valid result across reads. |
| Trend history | Store one snapshot per technology and day; recomputing the same day updates that snapshot. |
| Import jobs | Isolate publisher failures, log outcomes, and make repeat imports safe. |
| Scheduled processing | Run one scheduler per deployment. Retain manual commands for recovery and smoke tests. |
| Migrations | Apply versioned Alembic migrations to both development and deployment databases. Use a separate PostgreSQL database for integration tests. |
