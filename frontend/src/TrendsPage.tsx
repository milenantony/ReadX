import { useEffect, useState } from "react";

type Kind = "technology" | "topic";
type Trend = {
  slug: string;
  name: string;
  articles: number;
  publisher_days: number;
  attention_score: number;
  previous_articles: number;
  growth_percent: number | null;
  direction: "rising" | "stable" | "declining";
};
type Report = { start: string; end: string; previous_start: string; previous_end: string; items: Trend[] };
type History = { name: string; days: { day: string; articles: number; publishers: number }[] };

const dateFormat = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", timeZone: "UTC" });

function dayLabel(day: string) {
  return dateFormat.format(new Date(day + "T00:00:00Z"));
}

function useTrendData<T>(url: string | null) {
  const [result, setResult] = useState<{ url: string; data?: T; failed?: boolean } | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!url) return;
    const request = new AbortController();
    fetch(url, { signal: request.signal }).then(async (response) => {
      if (!response.ok) throw new Error("Could not load coverage");
      const data: T = await response.json();
      if (!request.signal.aborted) setResult({ url, data });
    }).catch(() => { if (!request.signal.aborted) setResult({ url, failed: true }); });
    return () => request.abort();
  }, [url, attempt]);
  return {
    data: result?.url === url ? result?.data : undefined,
    error: result?.url === url && result?.failed,
    retry: () => { setResult(null); setAttempt((value) => value + 1); },
  };
}

export function TrendsPage() {
  const [kind, setKind] = useState<Kind>("technology");
  const [period, setPeriod] = useState("7");
  const [selected, setSelected] = useState("");
  const report = useTrendData<Report>(`/api/trends?kind=${kind}&days=${period}`);
  const active = report.data?.items.find((item) => item.slug === selected) ?? report.data?.items[0];
  const history = useTrendData<History>(
    active ? `/api/trends/${encodeURIComponent(active.slug)}?kind=${kind}&days=30` : null,
  );
  const peak = Math.max(1, ...(history.data?.days.map((day) => day.articles) ?? []));

  return (
    <main id="main-content" className="mx-auto max-w-4xl space-y-5 px-4 py-5 sm:px-6">
      <h1 className="text-2xl font-semibold">Tech trends</h1>
      <p className="text-slate-700">Explore news coverage by technology or topic. The score adds twice the number of articles and one point for each publisher active per day.</p>
      <div className="flex flex-wrap gap-4">
        <label>Coverage
          <select className="ml-2 rounded border bg-white px-2 py-1" value={kind} onChange={(event) => {
            setKind(event.target.value === "topic" ? "topic" : "technology");
            setSelected("");
          }}>
            <option value="technology">Technologies</option>
            <option value="topic">Topics</option>
          </select>
        </label>
        <label>Period
          <select className="ml-2 rounded border bg-white px-2 py-1" value={period} onChange={(event) => setPeriod(event.target.value)}>
            <option value="7">7 days</option>
            <option value="14">14 days</option>
            <option value="30">30 days</option>
          </select>
        </label>
      </div>
      {report.error ? (
        <p role="alert">Could not load coverage. <button className="underline" onClick={report.retry}>Try again</button></p>
      ) : !report.data ? <p role="status">Loading coverage…</p> : (
        <>
          <p className="text-sm text-slate-700">
            {dayLabel(report.data.start)}–{dayLabel(report.data.end)} compared with {dayLabel(report.data.previous_start)}–{dayLabel(report.data.previous_end)} (UTC)
          </p>
          {report.data.items.length === 0 ? <p>No coverage in this period.</p> : (
            <div className="overflow-x-auto rounded-md border border-slate-300 bg-white">
              <table className="w-full text-left">
                <caption className="sr-only">Coverage rankings</caption>
                <thead className="bg-slate-100">
                  <tr>{["Name", "Articles", "Score", "Change"].map((label) => <th className="p-2 sm:p-3" key={label}>{label}</th>)}</tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {report.data.items.map((item) => (
                    <tr className={active?.slug === item.slug ? "bg-slate-50" : undefined} key={item.slug}>
                      <td className="p-2 sm:p-3">
                        <button className="text-left underline" aria-pressed={active?.slug === item.slug} onClick={() => setSelected(item.slug)}>
                          {item.name}
                        </button>
                      </td>
                      <td className="p-2 sm:p-3">{item.articles}</td>
                      <td className="p-2 sm:p-3">{item.attention_score}</td>
                      <td className="p-2 capitalize sm:p-3">
                        {item.direction}{item.growth_percent !== null && ` (${item.growth_percent > 0 ? "+" : ""}${item.growth_percent}%)`}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {active && (
            <section className="space-y-3" aria-labelledby="history-heading">
              <h2 className="text-lg font-semibold" id="history-heading">{active.name} daily coverage</h2>
              {history.error ? (
                <p role="alert">Could not load the history. <button className="underline" onClick={history.retry}>Retry history</button></p>
              ) : !history.data ? <p role="status">Loading daily coverage…</p> : (
                <figure className="rounded-md border border-slate-300 bg-white p-4">
                  <figcaption className="mb-3 text-sm text-slate-700">Articles per day over the last 30 complete UTC days</figcaption>
                  <ul className="space-y-1" aria-label="Daily article counts">
                    {history.data.days.map((day) => (
                      <li className="grid grid-cols-[5rem_1fr_2rem] items-center gap-2 text-sm" key={day.day}>
                        <time dateTime={day.day}>{dayLabel(day.day)}</time>
                        <div aria-hidden="true" className="h-3 rounded bg-slate-100">
                          <div className="h-full rounded bg-slate-700" style={{ width: `${day.articles * 100 / peak}%` }} />
                        </div>
                        <span className="text-right">{day.articles}</span>
                      </li>
                    ))}
                  </ul>
                </figure>
              )}
            </section>
          )}
        </>
      )}
    </main>
  );
}
