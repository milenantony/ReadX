# ReadX article enrichment and tech trends

## Article enrichment

The scheduler enriches articles in a bounded batch after ingestion. It uses publisher-provided text from the reviewed Kubernetes and Rust sources. The article reader opens cached AI summaries through the AI summarizer button. Publisher images, feed text, and source references remain visible without opening the summary. Cloudflare, OpenAI, and Claude status feeds supply incident facts such as status, update times, or affected components. Kubernetes feed images are limited to HTTPS URLs hosted by kubernetes.io. Other publishers show the original reference and any reviewed feed text available to ReadX. With no API key, ReadX caches short snippets from eligible publisher text under **Publisher highlights**.

Gemini mode stores a summary, a plain-language technical explanation, and catalog-based AI tags. Article reads display cached results. When a result is missing, a signed-in reader can request generation for an eligible article using the AI summarizer button. The normal rule-based tags continue to drive discovery and trend statistics. An API failure leaves any publisher highlights visible. Rate limits and provider availability or configuration errors pause the current batch. Other per-article failures are retried with backoff up to three failures.

To enable live Gemini generation, set `GEMINI_API_KEY` in the root `.env` and set `GEMINI_MODEL` to a model available to your account. The default model is `gemini-3.8-flash`. The key remains server-side. Start with a small manual batch, then restart the scheduler if you want it to pick up the configuration. See [Google's Gemini setup guide](https://aistudio.google.com/docs/get-started).

## Trend reports

Open [Tech trends](http://127.0.0.1:5173/trends). Choose topics or technologies and a 7-, 14-, or 30-day window. The current window ends yesterday in UTC and is compared with the immediately preceding window of equal length. The history graph shows the last 30 complete UTC days.

- **Attention score** equals twice the number of articles plus the sum of distinct publishers per day. Known feeds from the same publisher count once each day.
- **Change** compares article counts. At least 20% growth is rising, a decrease of at least 20% is declining, and the values in between are stable. A tag with new articles and no previous coverage is rising and has no percentage.
- The score measures news coverage in ReadX's sources. Undated stories and disabled sources do not contribute to daily snapshots.

## Manual commands

After upgrading the database, run from `backend` in PowerShell.

```powershell
..\.venv\Scripts\python.exe -m app.news_jobs --enrich --limit 5
..\.venv\Scripts\python.exe -m app.news_jobs --rebuild-trends
..\.venv\Scripts\python.exe -m app.news_jobs --schedule
```

The scheduler imports feeds, rebuilds the most recent 90 days of coverage snapshots, and then processes the enrichment batch each hour by default.
