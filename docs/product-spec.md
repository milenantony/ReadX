# ReadX MVP specification

ReadX helps developers and CS students follow technology releases, emerging stacks, AI and IT incidents, company developments, and changes in hiring and layoffs. The [coverage plan](news-coverage.md) defines what belongs in the feed and how each story is sourced.

## User journeys

| Journey | Expected behavior | Phase |
| --- | --- | --- |
| Create and access an account | Register, sign in, refresh with session intact, and sign out | 1 |
| Browse recent technology news | See new items in published-date order, page through results, filter by publisher, and open original articles | 2 |
| Follow topics and technologies | Browse industry news by topic, choose technologies, and see a feed ranked by relevant tags | 3 |
| Understand an article | Read a cached summary or technical explanation where one is available, with the original link alongside it | 4 |
| Explore trends | View recent coverage and historical charts for technologies or categories | 5 |
| Find and save useful articles | Search, open article details, and add or remove personal bookmarks | 6 |

Public reading access and exact navigation are open product decisions. Account details, saved articles, and technology preferences are scoped to the signed-in account.

## News presentation

- Capture publisher, title, canonical link, publication timestamp when available, and any permitted feed excerpt.
- Display publisher attribution and a link to the original article wherever an article is presented.
- Identify AI-generated summaries in the UI and keep articles readable when AI results are unavailable.
- Label trends as news coverage or attention. Calculate them from article volume, source diversity, and changes over time.
- Use the project owner's design, color palette, and visual direction when provided.

## MVP acceptance criteria

- A reader can sign in, browse attributed articles, choose technologies, find relevant items, save an article, and sign out.
- The ingestion job imports from the approved source list, prevents duplicate canonical URLs, and continues processing after an individual source fails.
- A reader can see cached summaries and dated coverage trends on the responsive frontend.
- The deployed release passes migration and browser smoke checks. Logs show import failures and the time of the latest successful collection.
- Beta feedback is recorded and release-blocking defects are resolved.
