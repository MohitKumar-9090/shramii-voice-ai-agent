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
  Menu,
  X,
  RefreshCw,
  CalendarClock,
} from "lucide-react";
import {
  api,
  day,
  go,
  type Board,
  type Turn,
  type Resolution,
  type Visit,
  type Page,
} from "./api";
import { Knowledge, Diagnostics, Tests } from "./agents";
import { Overview, Customers, Review, Schedule, Waiting } from "./visits";
import { Simulator } from "./Simulator";
import "@fontsource-variable/inter";
import "./styles.css";

const pages = {
  overview: ["Overview", LayoutGrid],
  customers: ["Customers", Users],
  "call-simulator": ["Call simulator", PhoneCall],
  schedule: ["Schedule", CalendarDays],
  "human-review": ["Human review", Inbox],
  "knowledge-base": ["Knowledge base", BookOpen],
  diagnostics: ["Diagnostics", Flow],
  "test-center": ["Test center", FlaskConical],
} as const;
const routes = Object.keys(pages) as Page[];
function currentPage(): Page {
  const route = location.hash.slice(1) as Page;
  if (location.hash === "#agent-workflow") return "diagnostics";
  return routes.includes(route) ? route : "overview";
}

function App() {
  const [page, setPage] = useState(currentPage);
  const [board, setBoard] = useState<Board>();
  const [error, setError] = useState("");
  const [selectedId, select] = useState(1);
  const [busy, setBusy] = useState(false);
  const [drawer, setDrawer] = useState(false);
  const [filter, setFilter] = useState("All");
  const [actions, setActions] = useState<(Turn | Resolution)[]>([]);
  const [retry, setRetry] = useState<Turn>();
  const [sessionId, setSessionId] = useState(0);

  async function load() {
    setBusy(true);
    try {
      setError("");
      setBoard(await api<Board>("board"));
      setActions([]);
      setSessionId((id) => id + 1);
      select(1);
      setFilter("All");
      setRetry(undefined);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    void load();
    function navigate() {
      setPage(currentPage());
      setDrawer(false);
      window.scrollTo(0, 0);
    }
    function close(event: KeyboardEvent) {
      if (event.key === "Escape") setDrawer(false);
    }
    const desktop = window.matchMedia("(min-width: 1001px)");
    const closeDrawer = () => setDrawer(false);
    desktop.addEventListener("change", closeDrawer);
    window.addEventListener("hashchange", navigate);
    window.addEventListener("keydown", close);
    return () => {
      desktop.removeEventListener("change", closeDrawer);
      window.removeEventListener("hashchange", navigate);
      window.removeEventListener("keydown", close);
    };
  }, []);

  async function act(action: Turn | Resolution) {
    if (busy || !board) return false;
    setBusy(true);
    setError("");
    setRetry(undefined);
    try {
      if (board.isolated) {
        if (actions.length >= 32)
          throw Error(
            "You’ve reached the demo limit. Reset the demo to start a new session.",
          );
        const next = [...actions, action];
        setBoard(await api<Board>("session", { actions: next }));
        setActions(next);
      } else {
        if ("resolve" in action)
          await api("escalations/" + action.resolve + "/resolve", {
            note: action.note,
          });
        else await api("calls", action);
        setBoard(await api<Board>("board"));
      }
      return true;
    } catch (err) {
      setError((err as Error).message);
      if (!board.isolated && "event_id" in action) setRetry(action);
      return false;
    } finally {
      setBusy(false);
    }
  }

  function open(visit: Visit) {
    select(visit.id);
    go("call-simulator");
  }
  function filterVisits(status: string) {
    setFilter(status);
    go("customers");
  }
  const visit =
    board?.visits.find((item) => item.id === selectedId) ?? board?.visits[0];
  const openCases =
    board?.reviews.filter((item) => !item.resolution).length ?? 0;
  const resetLabel = board?.isolated ? "Reset demo" : "Refresh board";
  return (
    <>
      <aside className={drawer ? "shown" : ""}>
        <div className="brand">
          <img src="/voice.svg" alt="" width="36" height="36" />
          Shramii
          <button
            aria-label="Close menu"
            className="mobile icon"
            onClick={() => setDrawer(false)}
          >
            <X />
          </button>
        </div>
        <nav aria-label="Dashboard">
          {routes.map((route) => {
            const [name, Icon] = pages[route];
            return (
              <div key={route}>
                {route === "diagnostics" && <small>Developer</small>}
                <button
                  className={page === route ? "selected" : ""}
                  aria-current={page === route ? "page" : undefined}
                  onClick={() => {
                    if (route === "customers" && page !== "customers")
                      setFilter("All");
                    go(route);
                    setDrawer(false);
                  }}
                >
                  <Icon size={18} />
                  {name}
                  {route === "human-review" && openCases > 0 && (
                    <span className="count">{openCases}</span>
                  )}
                </button>
              </div>
            );
          })}
        </nav>
      </aside>
      {drawer && (
        <button
          className="shade"
          aria-label="Close navigation"
          onClick={() => setDrawer(false)}
        />
      )}
      <main inert={drawer}>
        <div className="top">
          <button
            className="mobile icon"
            aria-label="Open menu"
            aria-expanded={drawer}
            onClick={() => setDrawer(true)}
          >
            <Menu />
          </button>
          <h1>{pages[page][0]}</h1>
          <div className="spacer" />
          {board && (
            <>
              <span className="live">
                {board.isolated ? "Demo session" : "Saved visits"}
              </span>
              <button
                className="soft reset"
                aria-label={resetLabel}
                title={resetLabel}
                disabled={busy}
                onClick={() => void load()}
              >
                <RefreshCw size={15} />
                <span>{board.isolated ? "Reset demo" : "Refresh"}</span>
              </button>
            </>
          )}
        </div>
        <article key={sessionId}>
          {error && (
            <div className="notice" role="alert">
              {error}
              {!board && (
                <button className="link" onClick={() => void load()}>
                  Retry
                </button>
              )}
              {retry && (
                <button className="link" onClick={() => void act(retry)}>
                  Try again
                </button>
              )}
            </div>
          )}
          {board ? (
            <>
              {page === "overview" && (
                <>
                  <div className="heading">
                    <div className="row">
                      <CalendarClock size={18} />
                      <b>{day(board.tomorrow)} · IST</b>
                    </div>
                    <button
                      className="primary"
                      disabled={!visit}
                      onClick={() => go("call-simulator")}
                    >
                      <PhoneCall size={16} />
                      Simulate call
                    </button>
                  </div>
                  <Overview
                    board={board}
                    open={open}
                    filterVisits={filterVisits}
                  />
                </>
              )}
              {page === "customers" && (
                <Customers board={board} open={open} initialFilter={filter} />
              )}
              {page === "call-simulator" &&
                (visit ? (
                  <Simulator
                    key={visit.id}
                    visit={visit}
                    visits={board.visits}
                    technician={
                      board.technicians.find((t) => t.id === visit.tech_id)
                        ?.name
                    }
                    events={board.events.filter(
                      (event) => event.turn.visit_id === visit.id,
                    )}
                    select={select}
                    act={act}
                    busy={busy}
                  />
                ) : (
                  <p>No visits available for a call.</p>
                ))}
              {page === "schedule" && (
                <div className="stack big">
                  <Schedule board={board} open={open} />
                  <Waiting board={board} />
                </div>
              )}
              {page === "human-review" && (
                <Review board={board} act={act} busy={busy} />
              )}
              {page === "diagnostics" && (
                <Diagnostics events={board.events} visits={board.visits} />
              )}
              {page === "knowledge-base" && <Knowledge />}
              {page === "test-center" && <Tests />}
            </>
          ) : (
            !error && <div className="empty">Loading visits…</div>
          )}
        </article>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
