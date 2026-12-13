import { useEffect, useState } from "react";

export type Tag = { id: number; kind: "topic" | "technology"; slug: string; name: string };

export function Preferences({ tags, onSaved }: { tags: Tag[]; onSaved: () => void }) {
  const [selected, setSelected] = useState<number[] | null>(null);
  const [status, setStatus] = useState("loading");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const request = new AbortController();
    setStatus("loading");
    fetch("/api/me/preferences", { signal: request.signal }).then(async (response) => {
      if (!response.ok) throw new Error("Could not load preferences");
      setSelected((await response.json()).tag_ids);
      setStatus("");
    }).catch(() => { if (!request.signal.aborted) setStatus("load-error"); });
    return () => request.abort();
  }, [attempt]);

  async function save() {
    setStatus("saving");
    try {
      const response = await fetch("/api/me/preferences", {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tag_ids: selected }),
      });
      if (!response.ok) throw new Error("Could not save preferences");
      setStatus("saved");
      onSaved();
    } catch {
      setStatus("save-error");
    }
  }

  return (
    <details className="rounded-md border border-slate-300 bg-surface p-4">
      <summary className="cursor-pointer font-medium">Follow topics and technologies</summary>
      {status === "loading" && <p>Loading preferences…</p>}
      {status === "load-error" && (
        <div><p role="alert">Could not load preferences.</p>
          <button className="underline" onClick={() => setAttempt(attempt + 1)}>Retry preferences</button>
        </div>
      )}
      {selected && (
        <form className="mt-3 space-y-3" onSubmit={(event) => { event.preventDefault(); void save(); }}>
          {(["topic", "technology"] as const).map((kind) => (
            <fieldset key={kind} disabled={status === "saving"}>
              <legend className="font-medium">{kind === "topic" ? "Topics" : "Technologies"}</legend>
              <div className="mt-1 grid gap-2 sm:grid-cols-2">
                {tags.filter((tag) => tag.kind === kind).map(({ id, name }) => (
                  <label key={id} className="flex items-start gap-2">
                    <input className="mt-1" type="checkbox" checked={selected.includes(id)} onChange={(event) => {
                      setStatus("");
                      setSelected(event.target.checked ? [...selected, id] : selected.filter((value) => value !== id));
                    }} />
                    {name}
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
          <button className="rounded border border-slate-400 px-3 py-2" disabled={status === "saving"}>Save preferences</button>
          {status === "saved" && <p role="status">Preferences saved.</p>}
          {status === "save-error" && <p role="alert">Could not save preferences.</p>}
        </form>
      )}
    </details>
  );
}
