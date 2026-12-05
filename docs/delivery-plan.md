# ReadX delivery plan

[Roadmap and daily work for Days 11–20](roadmap.md)

## Feature dependencies

```mermaid
flowchart LR
    P1["1. Accounts and app foundation"] --> P2["2. News ingestion and feed"]
    P2 --> P3["3. Technology tags and preferences"]
    P3 --> P4["4. Cached AI enrichment"]
    P3 --> P5["5. Coverage trends"]
    P2 & P3 & P4 & P5 --> P6["6. Complete the frontend"]
    P6 --> P7["7. Production readiness"]
    P7 --> P8["8. Beta and public release"]
    P8 --> P9["9. Post-MVP improvements"]
```

Build each feature through its database, API, and basic browser flow. Phase 6 completes the shared design and navigation across those flows.

| Phase | Work packages | Exit check |
| --- | --- | --- |
| 1 | Local environment, API proxy, user and session migrations, auth screens | PostgreSQL, API, build, and Edge authentication verified |
| 2 | Source registry, import command, deduplication, listing API, feed, scheduler | A scheduled import produces unique attributed stories visible in the browser |
| 3 | Topic categories, broader source selection, seed technology catalog, rule-based tagging, account preferences, and ranked feed | Readers can filter industry news by topic, and changing a technology preference changes the feed for that account |
| 4 | Gemini adapter, article processing, structured output validation, stored results, fallback UI | Refreshes serve cached results, and a provider failure leaves the article accessible |
| 5 | Trend formula, daily snapshots, history queries, charts | Known input counts produce expected results and repeated runs preserve one snapshot per day and technology |
| 6 | Apply provided visual direction, unify navigation, complete search and bookmarks, review accessibility and responsive layouts | A browser test covers browsing, searching, bookmarking, and preferences |
| 7 | Choose public hosting, configure secrets and same-origin routing, apply migrations, verify schedules, review security and performance | Public staging passes smoke checks and the latest import is visible in logs |
| 8 | Run beta, review relevance and source quality, fix priority bugs, publish MVP | Public URL works and beta findings are captured in a prioritized backlog |
| 9 | Evaluate alerts, newsletters, and community features | Prioritize using feedback and usage from the MVP |

## Open decisions

| Decide by | Decision |
| --- | --- |
| Phase 4 | Gemini model, text inputs allowed for each source, usage budget, and retry policy |
| Phase 5 | Trend scoring formula, time windows, and coverage labels |
| Frontend visual work | Owner-provided design, colors, typography, and layout |
| Phase 7 | Hosting providers, scheduler process, backups, and operating budget |

## Release checks

- Run migrations on a staging database and confirm the existing account and article rows are preserved.
- Run backend integration tests, a production frontend build, and a browser smoke test against the deployed frontend and API.
- Verify the scheduler survives a restart and that only one scheduler is active. Confirm a failing source does not interrupt other imports.
- Check account isolation, secure cookies over HTTPS, environment-managed credentials, backups, and access to deployment and job logs.

## Operating plan

| Area | Plan |
| --- | --- |
| Local development | Use the existing project-local Python environment and separate PostgreSQL development and test databases. |
| Beta and production budget | Track frontend hosting, API and scheduler compute, managed PostgreSQL, domain, and AI usage. Confirm provider pricing and plan eligibility when selecting hosting. |
| Source quality and attribution | Start with a small source list, track failures, and retain publisher names and original links. Review permitted excerpt and AI input use during source selection. |
| Job and database growth | Track runtime, article volume, failed sources, and database size. Tune collection cadence, indexes, and retention from observed usage. |
| AI cost and quality | Cache enrichment per article, track errors and usage, and keep original source links visible when summaries are missing or inaccurate. |
| Trend interpretation | Show dates and coverage criteria with trend results. Use a consistent daily aggregation rule and review unexpected spikes. |
