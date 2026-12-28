export type Source = {
  id: string;
  title: string;
  answer: string;
  score?: number;
};
export type Turn = {
  visit_id: number;
  kind: "key" | "no_answer" | "text" | "start";
  text: string;
  event_id: string;
};
export type Resolution = { resolve: string; note: string };
export type LogEntry = {
  node: string;
  reason: string;
  next: string;
  at: string;
};
export type Result = {
  action: string;
  message: string;
  reason: string;
  handoff: boolean;
  logs: LogEntry[];
  created_at: string;
  turn: Turn;
  details?: Record<string, unknown>;
  sources?: Source[];
  alternatives?: string[];
};
export type Visit = {
  id: number;
  name: string;
  area: string;
  day: string | null;
  slot: number | null;
  tech_id: number | null;
  status: string;
  do_not_call: boolean;
  attempts: number;
  details: Record<string, unknown>;
};
export type Board = {
  isolated: boolean;
  tomorrow: string;
  visits: Visit[];
  events: Result[];
  reviews: {
    event_id: string;
    visit_id: number;
    reason: string;
    urgent: boolean;
    resolution: string | null;
  }[];
  technicians: { id: number; name: string }[];
  waiting: {
    name: string;
    area: string;
    slot: number | null;
    customer_id: number;
    position: number;
  }[];
  availability: { day: string; slot: number; tech_id: number }[];
};
export type Case = {
  id: number;
  name: string;
  expected: string;
  actual?: string;
  passed?: boolean;
  events?: Result[];
};
export async function api<T>(path: string, payload?: unknown): Promise<T> {
  const r = await fetch(
    "/api/" + path,
    payload === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
  );
  const data = await r.json().catch(() => null);
  if (!r.ok || !data)
    throw Error(data?.detail || "Service unavailable. Try again.");
  return data;
}
export const hour = (h: number | null) =>
  h === null ? "—" : String(h).padStart(2, "0") + ":00";
export const day = (v: string | null) =>
  v
    ? new Date(v + "T12:00:00").toLocaleDateString("en-GB", {
        day: "numeric",
        month: "short",
        weekday: "short",
      })
    : "—";
export const initials = (name: string) =>
  name
    .split(" ")
    .map((x) => x[0])
    .join("");
export const title = (s: string) =>
  s.charAt(0).toUpperCase() + s.slice(1).replaceAll("_", " ");

export type Page =
  | "overview"
  | "customers"
  | "call-simulator"
  | "schedule"
  | "human-review"
  | "agent-workflow"
  | "knowledge-base"
  | "test-center";
export function go(page: Page) {
  location.hash = page;
}
