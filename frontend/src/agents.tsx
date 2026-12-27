import { useEffect, useRef, useState } from "react";
import {
  Phone,
  PhoneMissed,
  Send,
  Mic,
  Volume2,
  Search,
  Play,
  Check,
  ChevronRight,
  ArrowDown,
  AudioLines,
} from "lucide-react";
import { api, title, day, hour } from "./api";
import type { Source, Case, Result, Visit, Turn } from "./api";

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
type SpeechInput = {
  lang: string;
  start: () => void;
  abort: () => void;
  onresult: (e: { results: { transcript: string }[][] }) => void;
  onerror: () => void;
  onend: () => void;
};
export function Simulator({
  v,
  visits,
  events,
  select,
  act,
  busy,
}: {
  v: Visit;
  visits: Visit[];
  events: Result[];
  select: (n: number) => void;
  act: (t: Turn) => Promise<boolean>;
  busy: boolean;
}) {
  const [text, set] = useState(""),
    [lang, language] = useState("en-IN"),
    [speech, status] = useState(""),
    [listening, listen] = useState(false);
  const active = useRef<SpeechInput | null>(null);
  const latest = events.at(-1),
    box = useRef<HTMLDivElement>(null);
  const speechWindow = window as unknown as Record<
    string,
    new () => SpeechInput
  >;
  const Recognition =
    speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
  const blocked = v.do_not_call || ["cancelled", "review"].includes(v.status);
  useEffect(() => {
    if (box.current) box.current.scrollTop = box.current.scrollHeight;
  }, [events.length]);
  useEffect(
    () => () => {
      active.current?.abort();
      window.speechSynthesis?.cancel();
    },
    [],
  );
  const send = async (kind: string, value = "") => {
    if (busy) return;
    if (
      await act({
        kind,
        visit_id: v.id,
        text: value,
        event_id: crypto.randomUUID(),
      })
    )
      set("");
  };
  function record() {
    if (listening) {
      active.current?.abort();
      return;
    }
    try {
      const rec = new Recognition();
      active.current = rec;
      rec.lang = lang;
      rec.onresult = (e) => set(e.results[0][0].transcript);
      rec.onerror = () => status("Microphone unavailable. Type a reply below.");
      rec.onend = () => listen(false);
      rec.start();
      listen(true);
      status("");
    } catch {
      status("Speech input unavailable. Type a reply.");
    }
  }
  return (
    <div className="sim grid gap-5">
      <section className="panel stack">
        <label htmlFor="caller">Customer</label>
        <select
          id="caller"
          value={v.id}
          onChange={(e) => select(+e.target.value)}
        >
          {visits.map((x) => (
            <option value={x.id} key={x.id}>
              {x.name} · #{x.id}
            </option>
          ))}
        </select>
        <p>
          {day(v.day)} · {hour(v.slot)} IST
        </p>
        <span className={"tag " + v.status}>
          {v.do_not_call ? "Do not call" : title(v.status)}
        </span>
        <button
          className="primary"
          disabled={busy || blocked}
          onClick={() => send("start")}
        >
          <Phone size={16} /> Start call
        </button>
        <div className="keys">
          {"123456789*0#".split("").map((k) => (
            <button
              key={k}
              disabled={busy || blocked}
              onClick={() => send("key", k)}
            >
              {k}
              <small>{["", "Confirm", "Cancel", "Move"][+k] || ""}</small>
            </button>
          ))}
        </div>
        <button
          className="soft"
          disabled={busy || blocked}
          onClick={() => send("no_answer")}
        >
          <PhoneMissed size={16} /> No answer · {v.attempts}/3
        </button>
        {blocked && <p>Automated calls paused.</p>}
      </section>
      <section className="panel chat">
        <header>
          <h2>Conversation</h2>
          <select
            aria-label="Speech language"
            value={lang}
            onChange={(e) => language(e.target.value)}
          >
            <option value="en-IN">English</option>
            <option value="hi-IN">हिन्दी</option>
          </select>
        </header>
        <div className="chatbody" ref={box}>
          {events.length ? (
            <Transcript events={events} />
          ) : (
            <div className="empty">
              <AudioLines size={36} />
              <h3>Ready for a simulated call</h3>
              <p>
                Start the call or enter a customer reply. Use fictional details
                only.
              </p>
            </div>
          )}
        </div>
        {latest && "speechSynthesis" in window && (
          <button
            className="link"
            onClick={() => {
              window.speechSynthesis.cancel();
              window.speechSynthesis.speak(
                new SpeechSynthesisUtterance(latest.message),
              );
            }}
          >
            <Volume2 size={16} /> Read last reply
          </button>
        )}
        {speech && <p role="status">{speech}</p>}
        <form
          className="row composer"
          onSubmit={(e) => {
            e.preventDefault();
            if (text.trim()) send("text", text.trim());
          }}
        >
          <input
            aria-label="Customer reply"
            maxLength={500}
            value={text}
            placeholder="English, Hindi or Hinglish…"
            onChange={(e) => set(e.target.value)}
          />
          {Recognition && (
            <button
              type="button"
              title="Voice input"
              className="icon"
              onClick={record}
            >
              {listening ? "Stop" : <Mic size={17} />}
            </button>
          )}
          <button
            className="primary"
            aria-label="Send reply"
            disabled={busy || !text.trim()}
          >
            <Send size={17} />
          </button>
        </form>
      </section>
      <section className="panel stack evidence">
        <h2>Turn details</h2>
        {latest ? (
          <>
            <span
              className={"tag " + (latest.handoff ? "review" : "confirmed")}
            >
              {title(latest.action)}
            </span>
            <p>{latest.reason}</p>
            <h3>Workflow · {title(latest.logs.at(-1)!.node)}</h3>
            <div className="steps">
              {latest.logs.map((l) => (
                <span key={l.node}>{title(l.node)}</span>
              ))}
            </div>
            <h3>Structured output</h3>
            <pre>
              {JSON.stringify(
                latest.details ?? {
                  action: latest.action,
                  sources: latest.sources ?? [],
                },
                null,
                2,
              )}
            </pre>
          </>
        ) : (
          <p>
            Responses and extracted facts will appear here after the first turn.
          </p>
        )}
      </section>
    </div>
  );
}

export function Workflow({ events }: { events: Result[] }) {
  const [edges, set] = useState<{ source: string; target: string }[]>([]),
    [error, err] = useState(""),
    [id, pick] = useState("");
  useEffect(() => {
    api<{ edges: typeof edges }>("graph")
      .then((g) => set(g.edges))
      .catch((e) => err(e.message));
  }, []);
  const r = events.find((e) => e.turn.event_id === id) ?? events.at(-1);
  return (
    <div className="two">
      <section className="panel stack">
        <h2>Graph routes</h2>
        <p>{error || "Highlighted nodes ran during the selected turn."}</p>
        {[
          "validate",
          "calling",
          "detail",
          "retrieval",
          "decision",
          "human",
          "persist",
          "complete",
        ].map((n, i) => (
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
              {edges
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
  const [q, set] = useState(""),
    [data, show] = useState<{
      sources: Source[];
      answer?: string;
      handoff?: boolean;
    }>({ sources: [] }),
    [error, err] = useState("");
  const search = (s: string) =>
    api<typeof data>("knowledge?q=" + encodeURIComponent(s))
      .then((d) => {
        show(d);
        err("");
      })
      .catch((e) => err(e.message));
  useEffect(() => {
    search("");
  }, []);
  return (
    <>
      <form
        className="row mb-5"
        onSubmit={(e) => {
          e.preventDefault();
          search(q);
        }}
      >
        <input
          maxLength={150}
          aria-label="Policy search"
          placeholder="Ask about inspection fees, service hours or cancellation…"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        <button className="primary">
          <Search size={16} />
          Search
        </button>
        <button
          type="button"
          className="soft"
          onClick={() => {
            set("");
            search("");
          }}
        >
          All
        </button>
      </form>
      {error && <p>{error}</p>}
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
        <button className="primary" disabled={busy} onClick={() => run()}>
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
              <ArrowDown size={16} />
              <Logs r={r.events.at(-1)!} />
            </details>
          )}
        </div>
      ))}
    </section>
  );
}
