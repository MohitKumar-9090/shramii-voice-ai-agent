import { useEffect, useState } from "react";
import { Search, Play, Check, ChevronRight, AudioLines } from "lucide-react";
import { api, title } from "./api";
import type { Source, Case, Result } from "./api";

export function Sources({ items }: { items?: Source[] }) {
  return (
    <>
      {items?.map((s) => (
        <div className="source" key={s.id}>
          <small>
            {s.id}{" "}
            {s.score !== undefined &&
              " · " + Math.round(s.score * 100) + "% similarity"}
          </small>
          <h3>{s.title}</h3>
          <p>{s.answer}</p>
        </div>
      ))}
    </>
  );
}
export function Transcript({ events }: { events: Result[] }) {
  return (
    <div className="thread">
      {events.map((r) => (
        <div key={r.turn.event_id}>
          <div className="customer">{r.turn.text || title(r.turn.kind)}</div>
          <div className="reply">
            <b>
              <AudioLines size={15} /> Shramii
            </b>
            {r.message}
            <Sources items={r.sources} />
          </div>
        </div>
      ))}
    </div>
  );
}
export function Logs({ r }: { r: Result }) {
  return (
    <div className="logs">
      {r.logs.map((l) => (
        <div key={l.node}>
          <Check size={15} />
          <div>
            <b>
              {title(l.node)} → {title(l.next)}
            </b>
            <p>{l.reason}</p>
          </div>
        </div>
      ))}
    </div>
  );
}
export function Workflow({ events }: { events: Result[] }) {
  const [graph, setGraph] = useState<{
      nodes: { id: string }[];
      edges: { source: string; target: string }[];
    }>({ nodes: [], edges: [] }),
    [error, err] = useState(""),
    [id, pick] = useState("");
  useEffect(() => {
    api<typeof graph>("graph")
      .then(setGraph)
      .catch((e) => err(e.message));
  }, []);
  const r = events.find((e) => e.turn.event_id === id) ?? events.at(-1);
  return (
    <div className="two">
      <section className="panel stack">
        <h2>Graph routes</h2>
        <p>{error || "Highlighted nodes ran during the selected turn."}</p>
        {graph.nodes
          .filter((node) => !node.id.startsWith("__"))
          .map(({ id: n }, i) => (
            <div
              className={
                "node " + (r?.logs.some((l) => l.node === n) ? "ran" : "")
              }
              key={n}
            >
              <b>
                {i + 1} · {title(n)}
              </b>
              <ChevronRight size={16} />
              <p>
                {graph.edges
                  .filter((e) => e.source === n)
                  .map((e) => title(e.target.replaceAll("_", "")))
                  .join(" / ")}
              </p>
            </div>
          ))}
      </section>
      <section className="panel stack">
        <h2>Execution log</h2>
        {r ? (
          <>
            <select
              aria-label="Choose turn"
              value={r.turn.event_id}
              onChange={(e) => pick(e.target.value)}
            >
              {[...events].reverse().map((e) => (
                <option key={e.turn.event_id} value={e.turn.event_id}>
                  #{e.turn.visit_id} · {e.turn.text || title(e.turn.kind)} ·{" "}
                  {title(e.action)}
                </option>
              ))}
            </select>
            <p>{r.reason}</p>
            <Logs r={r} />
          </>
        ) : (
          <p>Run a call to inspect its execution path.</p>
        )}
      </section>
    </div>
  );
}
export function Knowledge() {
  const [query, setQuery] = useState(""),
    [busy, setBusy] = useState(false),
    [data, setData] = useState<{
      sources: Source[];
      answer?: string;
      handoff?: boolean;
    }>({ sources: [] }),
    [error, setError] = useState("");
  async function search(text: string) {
    setBusy(true);
    setError("");
    try {
      setData(
        await api<typeof data>("knowledge?q=" + encodeURIComponent(text)),
      );
    } catch (err) {
      setData({ sources: [] });
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    void search("");
  }, []);
  return (
    <>
      <form
        className="row mb-5"
        onSubmit={(e) => {
          e.preventDefault();
          if (!busy) void search(query);
        }}
      >
        <input
          maxLength={150}
          aria-label="Policy search"
          placeholder="Ask about inspection fees, service hours or cancellation…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button disabled={busy} className="primary">
          <Search size={16} />
          Search
        </button>
        <button
          type="button"
          disabled={busy}
          className="soft"
          onClick={() => {
            setQuery("");
            void search("");
          }}
        >
          All
        </button>
      </form>
      {busy && <p role="status">Searching…</p>}
      {error && <p role="alert">{error}</p>}
      {data.handoff && (
        <div className="notice">
          No verified answer. A call would route to human review.
        </div>
      )}
      <div className="two kb">
        <Sources items={data.sources} />
      </div>
    </>
  );
}
export function Tests() {
  const [data, set] = useState<Case[]>([]),
    [busy, wait] = useState(false),
    [error, err] = useState("");
  useEffect(() => {
    api<Case[]>("scenarios")
      .then(set)
      .catch((e) => err(e.message));
  }, []);
  async function run(id?: number) {
    wait(true);
    err("");
    try {
      const rows = await api<Case[]>(
        "scenarios" + (id ? "?case=" + id : ""),
        {},
      );
      set((old) => old.map((r) => rows.find((x) => x.id === r.id) ?? r));
    } catch (e) {
      err((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return (
    <section className="panel">
      <header>
        <h2>{data.filter((r) => r.passed).length} / 8 passed</h2>
        <button
          className="primary"
          disabled={busy || !data.length}
          onClick={() => run()}
        >
          <Play size={16} />
          Run all eight
        </button>
      </header>
      {error && <p>{error}</p>}
      {data.map((r) => (
        <div className="testcase" key={r.id}>
          <div className="row">
            <b>
              {r.id}. {r.name}
            </b>
            <p>Expected · {r.expected}</p>
            <span
              className={
                "tag " +
                (r.passed === undefined
                  ? ""
                  : r.passed
                    ? "confirmed"
                    : "review")
              }
            >
              {r.actual ? "Actual · " + r.actual : "Not run"}
            </span>
            <button className="soft" disabled={busy} onClick={() => run(r.id)}>
              Run
            </button>
          </div>
          {r.events && (
            <details>
              <summary>Transcript &amp; execution log</summary>
              <Transcript events={r.events} />

              {r.events.map((event) => (
                <div key={event.turn.event_id}>
                  <h3>{title(event.action)}</h3>
                  <Logs r={event} />
                </div>
              ))}
            </details>
          )}
        </div>
      ))}
    </section>
  );
}
