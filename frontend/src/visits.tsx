import { useState } from "react";
import {
  ArrowUpRight,
  ArrowRight,
  ChevronRight,
  Phone,
  PhoneCall,
  ShieldCheck,
} from "lucide-react";
import {
  go,
  day,
  hour,
  initials,
  title,
  type Board,
  type Visit,
  type Resolution,
} from "./api";
import { Transcript } from "./agents";
type Props = { board: Board; open: (visit: Visit) => void };
function Badge({ visit }: { visit: Visit }) {
  return <span className={"tag " + visit.status}>{title(visit.status)}</span>;
}
export function Schedule({
  board,
  open,
  compact = false,
}: Props & { compact?: boolean }) {
  const [selectedDay, setSelectedDay] = useState(board.tomorrow);
  const hours = [...new Set(board.availability.map((x) => x.slot))].sort(
    (left, right) => left - right,
  );
  const slots = board.availability.filter((a) => a.day === selectedDay);
  const taken = board.visits.filter((visit) => visit.day === selectedDay);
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
          <button className="link" onClick={() => go("schedule")}>
            Full schedule <ArrowUpRight size={15} />
          </button>
        ) : (
          <select
            aria-label="Service day"
            value={selectedDay}
            onChange={(e) => setSelectedDay(e.target.value)}
          >
            {[...new Set(board.availability.map((a) => a.day))].map((d) => (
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
          {hours.map((start) => (
            <small key={start}>
              {hour(start)} – {hour(start + 2)}
            </small>
          ))}
        </div>
        {board.technicians.map((technician) => (
          <div className="tech" key={technician.id}>
            <div className="person">
              <span className={"avatar a" + technician.id}>
                {initials(technician.name)}
              </span>
              <b>{technician.name}</b>
            </div>
            {hours.map((start) => {
              const visit = taken.find(
                (visit) =>
                  visit.slot === start && visit.tech_id === technician.id,
              );
              return visit ? (
                <button
                  key={start}
                  aria-label={`${visit.name}, ${hour(start)}, ${visit.status} with ${technician.name}`}
                  className={"booking " + visit.status}
                  onClick={() => open(visit)}
                >
                  <small className="mobile">{hour(start)}</small>
                  <b>{visit.name}</b>
                  <span>{visit.area}</span>
                </button>
              ) : (
                <div key={start} className="blank">
                  <small className="mobile">{hour(start)}</small>
                  {slots.some(
                    (a) => a.slot === start && a.tech_id === technician.id,
                  )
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
export function Waiting({ board }: { board: Board }) {
  return (
    <section className="panel">
      <header>
        <h2>
          Waiting list <span className="count">{board.waiting.length}</span>
        </h2>
        <small>First eligible</small>
      </header>
      {board.waiting.length ? (
        board.waiting.map((entry, i) => (
          <div className="listrow" key={entry.customer_id}>
            <span className="number">{String(i + 1).padStart(2, "0")}</span>
            <b>{entry.name}</b>
            <p>{entry.area}</p>
            <span>{entry.slot ? hour(entry.slot) : "Flexible"}</span>
          </div>
        ))
      ) : (
        <p className="p-5">All waiting customers allocated.</p>
      )}
    </section>
  );
}
export function Overview({
  board,
  open,
  filterVisits,
}: Props & { filterVisits: (filter: string) => void }) {
  const count = (s: string) =>
    board.visits.filter((visit) => visit.status === s).length;
  const unresolved = board.reviews.filter((r) => !r.resolution);
  const metrics = [
    { name: "Bookings", value: board.visits.length, filter: "All" },
    ...["confirmed", "pending", "rescheduled", "cancelled"].map((filter) => ({
      name: title(filter),
      value: count(filter),
      filter,
    })),
    { name: "Human review", value: unresolved.length, filter: "review" },
  ];
  return (
    <div className="stack big">
      <div className="metrics panel">
        {metrics.map(({ name, value, filter }) => (
          <button
            key={filter}
            onClick={() =>
              filter === "review" ? go("human-review") : filterVisits(filter)
            }
          >
            <p>{name}</p>
            <strong>{value}</strong>
            {filter === "review" && unresolved.some((x) => x.urgent) && (
              <span className="tag review">Urgent</span>
            )}
          </button>
        ))}
      </div>
      <Schedule board={board} open={open} compact />
      <div className="two">
        <Waiting board={board} />
        <section className="panel">
          <header>
            <h2>Call activity</h2>
            <button className="link" onClick={() => go("agent-workflow")}>
              Workflow <ArrowUpRight size={15} />
            </button>
          </header>
          {board.events.length ? (
            [...board.events]
              .reverse()
              .slice(0, 4)
              .map((e) => (
                <button
                  key={e.turn.event_id}
                  className="listrow"
                  onClick={() =>
                    open(
                      board.visits.find(
                        (visit) => visit.id === e.turn.visit_id,
                      )!,
                    )
                  }
                >
                  <Phone size={15} />
                  <b>
                    {
                      board.visits.find((visit) => visit.id === e.turn.visit_id)
                        ?.name
                    }
                  </b>
                  <span>{title(e.action)}</span>
                  <ChevronRight size={14} />
                </button>
              ))
          ) : (
            <div className="empty">
              <PhoneCall size={25} />
              <h3>No calls yet</h3>
              <button className="link" onClick={() => go("call-simulator")}>
                Simulate the first call <ArrowRight size={15} />
              </button>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
export function Customers({
  board,
  open,
  initialFilter,
}: Props & { initialFilter: string }) {
  const [query, setQuery] = useState(""),
    [filterBy, filter] = useState(initialFilter);
  const rows = board.visits.filter(
    (visit) =>
      (visit.name + " " + visit.area + " #" + visit.id)
        .toLowerCase()
        .includes(query.toLowerCase()) &&
      (filterBy === "All" ||
        visit.status === filterBy ||
        (filterBy === "Do not call" && visit.do_not_call)),
  );
  return (
    <section className="panel">
      <header>
        <input
          placeholder="Search name, area or visit ID"
          aria-label="Find customer"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <select
          aria-label="Filter visits"
          value={filterBy}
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
      {rows.map((visit) => (
        <button
          key={visit.id}
          className="customerrow"
          onClick={() => open(visit)}
        >
          <div className="person">
            <span className="avatar">{initials(visit.name)}</span>
            <div>
              <b>{visit.name}</b>
              <p>
                #{visit.id} · {visit.area}
              </p>
            </div>
          </div>
          <span>
            {day(visit.day)} · {hour(visit.slot)}
          </span>
          <Badge visit={visit} />
          <p>
            {visit.do_not_call
              ? "Do not call"
              : visit.status === "review"
                ? "Paused"
                : visit.status === "cancelled"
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
export function Review({
  board,
  act,
  busy,
}: {
  board: Board;
  act: (review: Resolution) => Promise<boolean>;
  busy: boolean;
}) {
  const [showResolved, setShowResolved] = useState(false);
  const rows = board.reviews
    .filter((review) => !!review.resolution === showResolved)
    .sort((left, right) => Number(right.urgent) - Number(left.urgent));
  return (
    <>
      <div className="row mb-5">
        {["Open", "Resolved"].map((x, i) => (
          <button
            key={x}
            className={showResolved === !!i ? "primary" : "soft"}
            onClick={() => setShowResolved(!!i)}
          >
            {x}
          </button>
        ))}
      </div>
      {!rows.length && (
        <div className="panel empty">
          <ShieldCheck />
          <h3>No {showResolved ? "resolved" : "open"} cases</h3>
        </div>
      )}
      <div className="two">
        {rows.map((review) => (
          <section className="panel stack" key={review.event_id}>
            <h2>
              {board.visits.find((visit) => visit.id === review.visit_id)?.name}{" "}
              <span className={"tag " + (review.urgent ? "review" : "pending")}>
                {review.urgent ? "Urgent" : "Review"}
              </span>
            </h2>
            <p>{review.reason}</p>
            <Transcript
              events={board.events
                .slice(
                  0,
                  board.events.findIndex(
                    (e) => e.turn.event_id === review.event_id,
                  ) + 1,
                )
                .filter((e) => e.turn.visit_id === review.visit_id)}
            />
            {review.resolution ? (
              <b>{review.resolution}</b>
            ) : (
              <form
                className="row"
                onSubmit={(e) => {
                  e.preventDefault();
                  const note = String(
                    new FormData(e.currentTarget).get("note"),
                  ).trim();
                  if (note) act({ resolve: review.event_id, note });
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
