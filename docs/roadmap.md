# ReadX development roadmap

The roadmap uses development days as milestones. The first public MVP is targeted for the end of Phase 8.

| Phase | Timing | Outcome | Status |
| --- | --- | --- | --- |
| 1. Foundation | Days 1–10 | FastAPI, React, PostgreSQL, migrations, registration, sign-in, a protected account page, and sign-out | Complete and verified |
| 2. News aggregation | Days 11–20 | Scheduled RSS imports and a feed with publisher attribution and original links | Complete |
| 3. Technology intelligence | Days 21–30 | Broader industry news, technology tagging, and a simple responsive feed with topic filters and personalized results | Complete |
| 4. AI integration | Days 31–40 | Cached summaries, technical explanations, and classification | Implemented; live Gemini validation requires credentials |
| 5. Trend intelligence | Days 41–50 | Daily and historical coverage metrics, trend charts, and weekly reports | Complete |
| 6. Frontend completion | Days 51–60 | Responsive navigation, searchable feed, technology discovery, and private bookmarks in the neutral palette | Complete |
| 7. Production readiness | Days 61–70 | Integration testing, security review, logging, local HTTPS staging, and restore rehearsal | Local release |
| 8. Beta and release | Days 71–80 | Beta feedback, priority fixes, and public MVP release | Planned |
| 9. Post-MVP | After release | Consider alerts and newsletters first, followed by profiles, discussions, and other community features | Backlog |

## Phase 2 daily plan

| Day | Work | Verification |
| --- | --- | --- |
| 11 | Pick an RSS source and define stored fields | Confirm publisher attribution, original links, dates, and available excerpts |
| 12 | Add news source and article tables with Alembic | Apply migration to a separate test database |
| 13 | Build a manual importer with feedparser | Import articles from one source |
| 14 | Normalize URLs and dates, handle missing fields, and deduplicate | Import the same feed twice and confirm article counts stay stable |
| 15 | Expose a news API with sorting, pagination, and publisher filtering | Verify pagination and filtered results |
| 16 | Connect the React feed to the API | Verify article titles, publisher names, and original links in the browser |
| 17 | Add periodic jobs with APScheduler | Verify a scheduled run and retain the manual import command |
| 18 | Expand toward 10–15 reliable RSS sources | Verify each added source imports successfully |
| 19 | Test malformed entries, retries, timeouts, and duplicate handling | Verify one failing source allows the rest to finish |
| 20 | Verify and document the full flow | Observe scheduled articles in the browser and document startup and troubleshooting |

## Phase 3 frontend plan

- **Day 27.** Add a compact ReadX header with account access, a topic selector, and a filter row for technology, publisher, and sort order. Show articles as a single-column list with title, publisher, date, topic labels, and an original link. Keep pagination below the list.
- **Day 28.** Keep **All news** available to everyone and add **For you** for signed-in readers. Put topic and technology follow controls in account preferences.
- **Day 29.** Check the layout at phone and desktop widths. Verify keyboard navigation, visible focus, readable wrapping, and loading, empty, and error states.

Use a neutral palette for the first layout. The project owner's colors and visual direction can be applied when provided.
