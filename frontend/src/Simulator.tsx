import { useEffect, useRef, useState } from "react";
import {
  Phone,
  PhoneMissed,
  Send,
  Mic,
  Volume2,
  AudioLines,
} from "lucide-react";
import { day, hour, title, type Result, type Visit, type Turn } from "./api";
import { Transcript } from "./agents";
type SpeechInput = {
  lang: string;
  start: () => void;
  abort: () => void;
  onresult: (e: { results: { transcript: string }[][] }) => void;
  onerror: () => void;
  onend: () => void;
};
export function Simulator({
  visit,
  visits,
  events,
  select,
  act,
  busy,
}: {
  visit: Visit;
  visits: Visit[];
  events: Result[];
  select: (n: number) => void;
  act: (t: Turn) => Promise<boolean>;
  busy: boolean;
}) {
  const [text, setText] = useState(""),
    [lang, setLanguage] = useState("en-IN"),
    [speech, setSpeechStatus] = useState(""),
    [listening, setListening] = useState(false);
  const active = useRef<SpeechInput | null>(null);
  const latest = events.at(-1),
    box = useRef<HTMLDivElement>(null);
  const speechWindow = window as unknown as Record<
    string,
    new () => SpeechInput
  >;
  const Recognition =
    speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
  const blocked =
    visit.do_not_call || ["cancelled", "review"].includes(visit.status);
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
  const send = async (kind: Turn["kind"], value = "") => {
    if (busy) return;
    if (
      await act({
        kind,
        visit_id: visit.id,
        text: value,
        event_id: crypto.randomUUID(),
      })
    )
      setText("");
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
      rec.onresult = (e) => setText(e.results[0][0].transcript);
      rec.onerror = () =>
        setSpeechStatus("Microphone unavailable. Type a reply below.");
      rec.onend = () => setListening(false);
      rec.start();
      setListening(true);
      setSpeechStatus("");
    } catch {
      setSpeechStatus("Speech input unavailable. Type a reply.");
    }
  }
  return (
    <div className="sim grid gap-5">
      <section className="panel stack">
        <label htmlFor="caller">Customer</label>
        <select
          id="caller"
          disabled={busy}
          value={visit.id}
          onChange={(e) => select(+e.target.value)}
        >
          {visits.map((x) => (
            <option value={x.id} key={x.id}>
              {x.name} · #{x.id}
            </option>
          ))}
        </select>
        <p>
          {day(visit.day)} · {hour(visit.slot)} IST
        </p>
        <span className={"tag " + visit.status}>
          {visit.do_not_call ? "Do not call" : title(visit.status)}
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
          <PhoneMissed size={16} /> No answer · {visit.attempts}/3
        </button>
        {blocked && <p>Automated calls paused.</p>}
      </section>
      <section className="panel chat">
        <header>
          <h2>Conversation</h2>
          {Recognition && (
            <select
              aria-label="Speech language"
              value={lang}
              onChange={(e) => setLanguage(e.target.value)}
            >
              <option value="en-IN">English</option>
              <option value="hi-IN">हिन्दी</option>
            </select>
          )}
        </header>
        <div aria-live="polite" className="chatbody" ref={box}>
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
            disabled={busy}
            maxLength={500}
            value={text}
            placeholder="English, Hindi or Hinglish…"
            onChange={(e) => setText(e.target.value)}
          />
          {Recognition && (
            <button
              type="button"
              title="Voice input"
              aria-label="Voice input"
              disabled={busy}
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
              className={"tag " + (latest.handoff ? "review" : latest.action)}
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
          <p>Waiting for a response.</p>
        )}
      </section>
    </div>
  );
}
