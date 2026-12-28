import { useEffect, useState } from "react";
import { Search, Play, Check, ChevronRight, CodeXml } from "lucide-react";
import { api, go, title } from "./api";
import type { Source, Case, Result, Visit } from "./api";
import { Transcript } from "./Transcript";

function Sources({ items }: { items: Source[] }) {
  return (
    <>
      {items.map((s) => (
        <div className="source" key={s.id}>
          <h3>{s.title}</h3>
          <p>{s.answer}</p>
        </div>
      ))}
    </>
  );
}
function Logs({ r }: { r: Result }) {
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
export function Diagnostics({
  events,
  visits,
}: {
  events: Result[];
  visits: Visit[];
}) {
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
  const byId = new Map(visits.map((v) => [v.id, v.name]));
  return (
    <div className="stack big">
      {r && (
        <div className="panel turn-picker">
          <label htmlFor="turn">Call history</label>
          <select
            id="turn"
            aria-label="Choose turn"
            value={r.turn.event_id}
            onChange={(e) => pick(e.target.value)}
          >
            {[...events].reverse().map((item, i) => (
              <option key={item.turn.event_id} value={item.turn.event_id}>
                {events.length - i}. {byId.get(item.turn.visit_id)} ·{" "}
                {title(item.action)} · {item.turn.text || title(item.turn.kind)}
              </option>
            ))}
          </select>
        </div>
      )}
      <div className="two">
        <section className="panel stack">
          <h2>Agent workflow</h2>
          {error ? (
            <p role="alert">{error}</p>
          ) : (
            r && <p>Highlighted steps ran for this reply.</p>
          )}
          {graph.nodes
            .filter((node) => !node.id.startsWith("__"))
            .map(({ id }) => (
              <div
                className={
                  "node " + (r?.logs.some((l) => l.node === id) ? "ran" : "")
                }
                key={id}
              >
                <b>{title(id)}</b>
                <ChevronRight size={16} />
                <p>
                  {graph.edges
                    .filter((edge) => edge.source === id)
                    .map((edge) => title(edge.target.replaceAll("_", "")))
                    .join(" / ")}
                </p>
              </div>
            ))}
        </section>
        {r ? (
          <section className="panel stack">
            <h2>Execution log</h2>
            <p>{r.reason}</p>
            <Logs r={r} />
          </section>
        ) : (
          <div className="panel empty">
            <h3>No calls to inspect</h3>
            <p>Make a call to see its route and decision.</p>
            <button className="link" onClick={() => go("call-simulator")}>
              Open call simulator <ChevronRight size={15} />
            </button>
          </div>
        )}
      </div>
      {r && (
        <details className="panel structured">
          <summary>
            <CodeXml size={16} /> Structured JSON
          </summary>
          <pre>{JSON.stringify(r, null, 2)}</pre>
        </details>
      )}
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
          placeholder="Search service policies"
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
          We couldn’t verify an answer. A coordinator can help with this
          question.
        </div>
      )}
      <div className="two kb">
        <Sources items={data.handoff ? [] : data.sources} />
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
        <h2>
          {data.some((row) => row.events)
            ? data.filter((row) => row.passed).length +
              " / " +
              data.length +
              " passed"
            : "Call scenarios"}
        </h2>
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
            <p>Expected · {title(r.expected)}</p>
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
              {r.actual ? "Actual · " + title(r.actual) : "Not run"}
            </span>
            <button className="soft" disabled={busy} onClick={() => run(r.id)}>
              Run
            </button>
          </div>
          {r.events && (
            <details>
              <summary>View scenario details</summary>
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
