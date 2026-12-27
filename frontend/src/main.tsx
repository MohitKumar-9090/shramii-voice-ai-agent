import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutGrid,
  Users,
  PhoneCall,
  CalendarDays,
  Workflow as Flow,
  BookOpen,
  FlaskConical,
  Inbox,
  CalendarCheck,
  Clock3,
  ArrowUpRight,
  ArrowRight,
  ChevronRight,
  Menu,
  X,
  Phone,
  CheckCheck,
  RefreshCw,
  ShieldCheck,
  CalendarClock,
} from "lucide-react";
import { api, day, hour, initials, title } from "./api";
import type { Board, Turn, Resolution, Visit } from "./api";
import { Knowledge, Workflow, Tests, Simulator, Transcript } from "./agents";
import "@fontsource-variable/inter";
import "./styles.css";

const nav = [
  [
    "Overview",
    LayoutGrid,
    "Tomorrow’s bookings, calls and technician coverage.",
  ],
  ["Customers", Users, "Find a visit and check contact preferences."],
  [
    "Call simulator",
    PhoneCall,
    "Simulate customer replies without placing real calls.",
  ],
  ["Schedule", CalendarDays, "Select a booked window to contact the customer."],
  [
    "Human review",
    Inbox,
    "Review flagged conversations and record the outcome.",
  ],
  [
    "Agent workflow",
    Flow,
    "Inspect routes from the compiled LangGraph workflow.",
  ],
  [
    "Knowledge base",
    BookOpen,
    "Search the service policies and example price list.",
  ],
  [
    "Test center",
    FlaskConical,
    "Run the official scenarios on fresh, isolated fixtures.",
  ],
] as const;
const go = (page: number) => {
  location.hash = nav[page][0].toLowerCase().replace(" ", "-");
};
const active = () =>
  Math.max(
    0,
    nav.findIndex(
      ([x]) => location.hash === "#" + x.toLowerCase().replace(" ", "-"),
    ),
  );
type Props = { b: Board; open: (v: Visit) => void };
function Badge({ v }: { v: Visit }) {
  return <span className={"tag " + v.status}>{title(v.status)}</span>;
}
function Schedule({ b, open, compact = false }: Props & { compact?: boolean }) {
  const [chosen, choose] = useState(b.tomorrow);
  const slots = b.availability.filter((a) => a.day === chosen);
  const taken = b.visits.filter((v) => v.day === chosen);
  return (
    <section className="panel schedule">
      <header>
        <div>
          <h2>Technician schedule</h2>
          <p>
            {taken.length} of {slots.length} windows booked ·{" "}
            {slots.length - taken.length} open
          </p>
        </div>
        {compact ? (
          <button className="link" onClick={() => go(3)}>
            Full schedule <ArrowUpRight size={15} />
          </button>
        ) : (
          <select
            aria-label="Service day"
            value={chosen}
            onChange={(e) => choose(e.target.value)}
          >
            {[...new Set(b.availability.map((a) => a.day))].map((d) => (
              <option key={d} value={d}>
                {day(d)}
              </option>
            ))}
          </select>
        )}
      </header>
      <div className="gridtable">
        <div className="times">
          <small>Technician</small>
          {[9, 11, 14, 16].map((h) => (
            <small key={h}>
              {hour(h)} – {hour(h + 2)}
            </small>
          ))}
        </div>
        {b.technicians.map((t) => (
          <div className="tech" key={t.id}>
            <div className="person">
              <span className={"avatar a" + t.id}>{initials(t.name)}</span>
              <b>{t.name}</b>
            </div>
            {[9, 11, 14, 16].map((h) => {
              const v = taken.find((v) => v.slot === h && v.tech_id === t.id);
              return v ? (
                <button
                  key={h}
                  className={"booking " + v.status}
                  onClick={() => open(v)}
                >
                  <small className="mobile">{hour(h)}</small>
                  <b>{v.name}</b>
                  <span>{v.area}</span>
                </button>
              ) : (
                <div key={h} className="blank">
                  <small className="mobile">{hour(h)}</small>
                  {slots.some((a) => a.slot === h && a.tech_id === t.id)
                    ? "Available"
                    : "Off shift"}
                </div>
              );
            })}
          </div>
        ))}
      </div>
      <div className="legend">
        {["Pending", "Confirmed", "Rescheduled", "Review"].map((s) => (
          <span key={s}>
            <i className={s.toLowerCase()} />
            {s}
          </span>
        ))}
      </div>
    </section>
  );
}
function Waiting({ b }: { b: Board }) {
  return (
    <section className="panel">
      <header>
        <h2>
          Waiting list <span className="count">{b.waiting.length}</span>
        </h2>
        <small>First eligible</small>
      </header>
      {b.waiting.length ? (
        b.waiting.map((w, i) => (
          <div className="listrow" key={w.customer_id}>
            <span className="number">{String(i + 1).padStart(2, "0")}</span>
            <b>{w.name}</b>
            <p>{w.area}</p>
            <span>{w.slot ? hour(w.slot) : "Flexible"}</span>
          </div>
        ))
      ) : (
        <p className="p-5">All waiting customers allocated.</p>
      )}
    </section>
  );
}
function Overview({ b, open }: Props) {
  const count = (s: string) => b.visits.filter((v) => v.status === s).length;
  const unresolved = b.reviews.filter((r) => !r.resolution);
  const metrics = [
    ["Total bookings", b.visits.length, CalendarCheck, "All visit records"],
    [
      "Confirmed",
      count("confirmed"),
      CheckCheck,
      count("rescheduled") + " rescheduled",
    ],
    ["Pending", count("pending"), Clock3, count("cancelled") + " cancelled"],
    [
      "Human review",
      unresolved.length,
      Inbox,
      unresolved.filter((x) => x.urgent).length + " urgent",
    ],
  ] as const;
  return (
    <div className="stack big">
      <div className="metrics">
        {metrics.map(([name, value, Icon, sub], i) => (
          <button
            key={name}
            onClick={() => go(i === 3 ? 4 : 1)}
            className="panel"
          >
            <div className={"metricicon a" + (i + 1)}>
              <Icon size={20} />
            </div>
            <div>
              <p>{name}</p>
              <strong>{value}</strong>
              <small>{sub}</small>
            </div>
          </button>
        ))}
      </div>
      <Schedule b={b} open={open} compact />
      <div className="two">
        <Waiting b={b} />
        <section className="panel">
          <header>
            <h2>Call activity</h2>
            <button className="link" onClick={() => go(5)}>
              Workflow <ArrowUpRight size={15} />
            </button>
          </header>
          {b.events.length ? (
            [...b.events]
              .reverse()
              .slice(0, 4)
              .map((e) => (
                <button
                  key={e.turn.event_id}
                  className="listrow"
                  onClick={() =>
                    open(b.visits.find((v) => v.id === e.turn.visit_id)!)
                  }
                >
                  <Phone size={15} />
                  <b>{b.visits.find((v) => v.id === e.turn.visit_id)?.name}</b>
                  <span>{title(e.action)}</span>
                  <ChevronRight size={14} />
                </button>
              ))
          ) : (
            <div className="empty">
              <PhoneCall size={25} />
              <h3>No calls yet</h3>
              <button className="link" onClick={() => go(2)}>
                Simulate the first call <ArrowRight size={15} />
              </button>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
function Customers({ b, open }: Props) {
  const [q, search] = useState(""),
    [f, filter] = useState("All");
  const rows = b.visits.filter(
    (v) =>
      (v.name + " " + v.area + " #" + v.id)
        .toLowerCase()
        .includes(q.toLowerCase()) &&
      (f === "All" || v.status === f || (f === "Do not call" && v.do_not_call)),
  );
  return (
    <section className="panel">
      <header>
        <input
          placeholder="Search name, area or visit ID"
          aria-label="Find customer"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <select
          aria-label="Filter visits"
          value={f}
          onChange={(e) => filter(e.target.value)}
        >
          {[
            "All",
            "pending",
            "confirmed",
            "rescheduled",
            "cancelled",
            "review",
            "Do not call",
          ].map((x) => (
            <option key={x} value={x}>
              {title(x)}
            </option>
          ))}
        </select>
      </header>
      {rows.map((v) => (
        <button key={v.id} className="customerrow" onClick={() => open(v)}>
          <div className="person">
            <span className="avatar">{initials(v.name)}</span>
            <div>
              <b>{v.name}</b>
              <p>
                #{v.id} · {v.area}
              </p>
            </div>
          </div>
          <span>
            {day(v.day)} · {hour(v.slot)}
          </span>
          <Badge v={v} />
          <p>
            {v.do_not_call
              ? "Do not call"
              : v.status === "review"
                ? "Paused"
                : v.status === "cancelled"
                  ? "Closed"
                  : "Calls allowed"}
          </p>
          <ChevronRight size={17} />
        </button>
      ))}
      {!rows.length && <div className="empty">No matching visits</div>}
    </section>
  );
}
function Review({
  b,
  act,
  busy,
}: {
  b: Board;
  act: (r: Resolution) => Promise<boolean>;
  busy: boolean;
}) {
  const [done, toggle] = useState(false);
  const rows = b.reviews
    .filter((r) => !!r.resolution === done)
    .sort((a, b) => +b.urgent - +a.urgent);
  return (
    <>
      <div className="row mb-5">
        {["Open", "Resolved"].map((x, i) => (
          <button
            key={x}
            className={done === !!i ? "primary" : "soft"}
            onClick={() => toggle(!!i)}
          >
            {x}
          </button>
        ))}
      </div>
      {!rows.length && (
        <div className="panel empty">
          <ShieldCheck />
          <h3>No {done ? "resolved" : "open"} cases</h3>
        </div>
      )}
      <div className="two">
        {rows.map((r) => (
          <section className="panel stack" key={r.event_id}>
            <h2>
              {b.visits.find((v) => v.id === r.visit_id)?.name}{" "}
              <span className={"tag " + (r.urgent ? "review" : "pending")}>
                {r.urgent ? "Urgent" : "Review"}
              </span>
            </h2>
            <p>{r.reason}</p>
            <Transcript
              events={b.events.filter((e) => e.turn.visit_id === r.visit_id)}
            />
            {r.resolution ? (
              <b>{r.resolution}</b>
            ) : (
              <form
                className="row"
                onSubmit={(e) => {
                  e.preventDefault();
                  const note = String(
                    new FormData(e.currentTarget).get("note"),
                  ).trim();
                  if (note) act({ resolve: r.event_id, note });
                }}
              >
                <input
                  name="note"
                  aria-label="Resolution"
                  maxLength={240}
                  required
                  pattern=".*\S.*"
                  placeholder="Resolution note"
                />
                <button className="primary" disabled={busy}>
                  Resolve
                </button>
              </form>
            )}
          </section>
        ))}
      </div>
    </>
  );
}
function App() {
  const [page, setPage] = useState(active),
    [b, update] = useState<Board>(),
    [error, err] = useState(""),
    [id, select] = useState(1),
    [busy, wait] = useState(false),
    [drawer, show] = useState(false),
    [actions, save] = useState<(Turn | Resolution)[]>([]);
  async function load() {
    try {
      err("");
      const board = await api<Board>("board");
      update(board);
      save([]);
      select(1);
    } catch (e) {
      err((e as Error).message);
    }
  }
  useEffect(() => {
    load();
    window.onhashchange = () => {
      setPage(active());
      show(false);
      window.scrollTo(0, 0);
    };
  }, []);
  async function act(t: Turn | Resolution) {
    if (busy || !b) return false;
    wait(true);
    err("");
    try {
      if (b.isolated) {
        if (actions.length >= 32)
          throw Error("Session full. Reset the demo to continue.");
        const next = [...actions, t];
        update(await api<Board>("session", { actions: next }));
        save(next);
      } else {
        await api(
          "resolve" in t ? "escalations/" + t.resolve + "/resolve" : "calls",
          t,
        );
        update(await api<Board>("board"));
      }
      return true;
    } catch (e) {
      err((e as Error).message);
      return false;
    } finally {
      wait(false);
    }
  }
  const open = (v: Visit) => {
    select(v.id);
    go(2);
  };
  const v = b?.visits.find((x) => x.id === id) ?? b?.visits[0];
  const reviews = b?.reviews.filter((r) => !r.resolution).length || 0;
  return (
    <>
      <aside className={drawer ? "shown" : ""}>
        <div className="brand">
          <div className="symbol">
            {[10, 19, 26, 16, 9].map((h) => (
              <i key={h} style={{ height: h }} />
            ))}
          </div>
          Shramii
          <button
            aria-label="Close menu"
            className="mobile icon"
            onClick={() => show(false)}
          >
            <X />
          </button>
        </div>
        <nav>
          {nav.map(([name, Icon], i) => (
            <div key={name}>
              {(i === 0 || i === 5) && (
                <small>{i ? "Intelligence" : "Workspace"}</small>
              )}
              <button
                className={page === i ? "selected" : ""}
                onClick={() => {
                  go(i);
                  show(false);
                }}
              >
                <Icon size={18} />
                {name}
                {i === 4 && reviews > 0 && (
                  <span className="count">{reviews}</span>
                )}
              </button>
            </div>
          ))}
        </nav>
        <footer>
          <div className="avatar a1">MK</div>
          <div>
            <b>Mohit Kumar</b>
            <p>Operations</p>
          </div>
        </footer>
      </aside>
      {drawer && (
        <button
          className="shade"
          aria-label="Close navigation"
          onClick={() => show(false)}
        />
      )}
      <main>
        <div className="top">
          <button
            className="mobile icon"
            aria-label="Open menu"
            onClick={() => show(true)}
          >
            <Menu />
          </button>
          <span className="desktop">Operations</span>
          <ChevronRight size={15} className="desktop" />
          <b>{nav[page][0]}</b>
          <div className="spacer" />
          {b && (
            <>
              <span className="live">
                <i />
                {b.isolated ? "Isolated demo" : "Local workspace"}
              </span>
              <button
                className="icon"
                title={b.isolated ? "Reset demo" : "Refresh board"}
                disabled={busy}
                onClick={load}
              >
                <RefreshCw size={16} />
              </button>
            </>
          )}
        </div>
        <article>
          <div className="heading">
            <div>
              <h1>{page === 0 ? "Visit overview" : nav[page][0]}</h1>
              <p>{nav[page][2]}</p>
            </div>
            <div className="row">
              {b && (
                <span className="date">
                  <CalendarClock size={16} />
                  {day(b.tomorrow)} · IST
                </span>
              )}
              {page === 0 && (
                <button className="primary" onClick={() => go(2)}>
                  <PhoneCall size={16} /> Simulate call
                </button>
              )}
            </div>
          </div>
          {error && (
            <div className="notice" role="alert">
              {error}{" "}
              {!b && (
                <button className="link" onClick={load}>
                  Retry
                </button>
              )}
            </div>
          )}
          {b && v ? (
            <>
              {page === 0 && <Overview b={b} open={open} />}
              {page === 1 && <Customers b={b} open={open} />}
              {page === 2 && (
                <Simulator
                  key={v.id}
                  v={v}
                  visits={b.visits}
                  events={b.events.filter((x) => x.turn.visit_id === v.id)}
                  select={select}
                  act={act}
                  busy={busy}
                />
              )}
              {page === 3 && (
                <div className="stack big">
                  <Schedule b={b} open={open} />
                  <Waiting b={b} />
                </div>
              )}
              {page === 4 && <Review b={b} act={act} busy={busy} />}
              {page === 5 && <Workflow events={b.events} />}
              {page === 6 && <Knowledge />}
              {page === 7 && <Tests />}
            </>
          ) : (
            !error && <div className="empty">Loading visit records…</div>
          )}
        </article>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

