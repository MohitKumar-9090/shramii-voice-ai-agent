import { AudioLines, BookOpen } from "lucide-react";
import type { Result } from "./api";

export function Transcript({
  events,
  customer = "Customer",
}: {
  events: Result[];
  customer?: string;
}) {
  return (
    <div className="thread">
      {events.map(({ turn, message, sources, action }) => (
        <div key={turn.event_id} className="exchange">
          {turn.kind === "text" || turn.kind === "key" ? (
            <div className="outgoing">
              <small>{customer}</small>
              <div className="customer" dir="auto">
                {turn.kind === "key" ? "Pressed " + turn.text : turn.text}
              </div>
            </div>
          ) : turn.kind === "start" && action === "menu" ? (
            <div className="call-marker">Call started</div>
          ) : null}
          {turn.kind === "no_answer" || action === "blocked" ? (
            <div className="call-marker reply">{message}</div>
          ) : (
            <div className="incoming">
              <small>
                <AudioLines size={15} aria-hidden="true" /> Shramii
              </small>
              <div className="reply">{message}</div>
              {action === "answer" && sources?.[0] && (
                <small className="citation">
                  <BookOpen size={13} />
                  {sources[0].title}
                </small>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
