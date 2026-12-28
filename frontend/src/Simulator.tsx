import { useEffect, useRef, useState } from "react";
import {
  Phone,
  PhoneMissed,
  Send,
  Mic,
  Volume2,
  Square,
  CalendarDays,
  UserRound,
  MapPin,
  Grip,
  MessagesSquare,
  ArrowRight,
} from "lucide-react";
import {
  day,
  hour,
  title,
  go,
  initials,
  type Result,
  type Visit,
  type Turn,
} from "./api";
import { Transcript } from "./Transcript";

type SpeechInput = {
  lang: string;
  start: () => void;
  abort: () => void;
  onresult: (e: { results: { transcript: string }[][] }) => void;
  onerror: (event: { error: string }) => void;
  onend: () => void;
};
export function Simulator({
  visit,
  visits,
  technician,
  events,
  select,
  act,
  busy,
}: {
  visit: Visit;
  visits: Visit[];
  technician?: string;
  events: Result[];
  select: (n: number) => void;
  act: (t: Turn) => Promise<boolean>;
  busy: boolean;
}) {
  const [text, setText] = useState("");
  const [lang, setLanguage] = useState("en-IN");
  const [speech, setSpeechStatus] = useState("");
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [keysOpen, setKeysOpen] = useState(false);
  const active = useRef<SpeechInput | null>(null);
  const latest = events.at(-1);
  const box = useRef<HTMLDivElement>(null);
  const speechWindow = window as unknown as Record<
    string,
    new () => SpeechInput
  >;
  const Recognition =
    speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
  const blocked =
    visit.do_not_call || ["cancelled", "review"].includes(visit.status);
  const canPlay =
    latest &&
    latest.turn.kind !== "no_answer" &&
    latest.action !== "blocked" &&
    "speechSynthesis" in window &&
    "SpeechSynthesisUtterance" in window;

  useEffect(() => {
    const pane = box.current;
    if (!pane) return;
    const showLatest = () => {
      pane.scrollTop = pane.scrollHeight;
    };
    showLatest();
    const observer = new ResizeObserver(showLatest);
    observer.observe(pane);
    return () => observer.disconnect();
  }, [latest?.turn.event_id, busy]);
  useEffect(
    () => () => {
      active.current?.abort();
      window.speechSynthesis?.cancel();
    },
    [],
  );

  function stopAudio() {
    window.speechSynthesis?.cancel();
    setSpeaking(false);
  }
  function play() {
    stopAudio();
    if (!canPlay || speaking) return;
    setSpeechStatus("");
    const speech = window.speechSynthesis;
    const words = new SpeechSynthesisUtterance(latest.message);
    const voices = speech.getVoices().filter((v) => /^en(-|_|$)/i.test(v.lang));
    const voice = voices.find((v) => v.lang === "en-IN") ?? voices[0];
    if (voice) words.voice = voice;
    words.lang = voice?.lang ?? "en-IN";
    words.onend = () => setSpeaking(false);
    words.onerror = (e) => {
      setSpeaking(false);
      if (!["canceled", "interrupted"].includes(e.error))
        setSpeechStatus("English playback is unavailable on this device.");
    };
    setSpeaking(true);
    speech.speak(words);
  }

  async function send(kind: Turn["kind"], value = "") {
    if (busy || listening) return;
    stopAudio();
    setSpeechStatus("");
    if (
      await act({
        kind,
        visit_id: visit.id,
        text: value,
        event_id: crypto.randomUUID(),
      })
    ) {
      if (kind === "text") setText("");
      setKeysOpen(
        kind === "start" ||
          (kind === "key" && !["1", "2", "3"].includes(value)),
      );
    }
  }
  function record() {
    if (listening) {
      active.current?.abort();
      return;
    }
    stopAudio();
    try {
      const rec = new Recognition();
      active.current = rec;
      rec.lang = lang;
      rec.onresult = (e) => {
        const transcript = e.results[0][0].transcript;
        if (transcript.length > 500)
          setSpeechStatus(
            "That reply is too long. Please try a shorter message.",
          );
        else setText(transcript);
      };
      rec.onerror = (e) => {
        if (e.error !== "aborted")
          setSpeechStatus(
            "We couldn’t hear you. Check your microphone or type your reply.",
          );
        setListening(false);
      };
      rec.onend = () => setListening(false);
      rec.start();
      setListening(true);
      setSpeechStatus("");
    } catch {
      setSpeechStatus("Voice input is unavailable. Please type your reply.");
    }
  }
  return (
    <div className="sim">
      <section className="panel controls" aria-label="Call controls">
        <div className="row visit-select">
          <span className="avatar">{initials(visit.name)}</span>
          <select
            id="caller"
            aria-label="Customer"
            disabled={busy || listening}
            value={visit.id}
            onChange={(e) => select(Number(e.target.value))}
          >
            {visits.map((v) => (
              <option value={v.id} key={v.id}>
                {v.name}
              </option>
            ))}
          </select>
        </div>
        <div className="booking-info">
          <div className="row between">
            <span>
              <MapPin size={15} />
              {visit.area}
            </span>
            <span className={"tag " + visit.status}>{title(visit.status)}</span>
          </div>
          {visit.day && visit.slot !== null && (
            <span>
              <CalendarDays size={15} />
              {day(visit.day)} · {hour(visit.slot)}–{hour(visit.slot + 2)} IST
            </span>
          )}
          {technician && (
            <span>
              <UserRound size={15} />
              {technician}
            </span>
          )}
        </div>
        <div className="call-actions">
          <button
            className="primary"
            disabled={busy || blocked || listening}
            onClick={() => send("start")}
          >
            <Phone size={16} />
            Start call
          </button>
          <button
            className="soft"
            disabled={busy || blocked || listening}
            onClick={() => send("no_answer")}
          >
            <PhoneMissed size={16} />
            No answer <span>{visit.attempts}/3</span>
          </button>
          <button
            className="icon keys-toggle"
            aria-label="Keypad"
            aria-expanded={keysOpen}
            aria-controls="keypad"
            disabled={blocked}
            onClick={() => setKeysOpen(!keysOpen)}
          >
            <Grip size={19} />
          </button>
        </div>
        {!blocked && (
          <div className={keysOpen ? "keys expanded" : "keys"} id="keypad">
            {"123456789*0#".split("").map((k) => (
              <button
                key={k}
                disabled={busy || listening}
                onClick={() => send("key", k)}
              >
                {k}
                {["1", "2", "3"].includes(k) && (
                  <small>
                    {["", "Confirm", "Cancel", "Reschedule"][Number(k)]}
                  </small>
                )}
              </button>
            ))}
          </div>
        )}
        {blocked && (
          <div className="call-pause">
            <p>
              {visit.do_not_call
                ? "This customer has opted out of automated calls."
                : visit.status === "cancelled"
                  ? "This visit was cancelled."
                  : "Calls are paused until a coordinator reviews this visit."}
            </p>
            {visit.status === "review" && (
              <button className="link" onClick={() => go("human-review")}>
                Open human review <ArrowRight size={15} />
              </button>
            )}
          </div>
        )}
      </section>
      <section className="panel chat" aria-label="Conversation">
        <header>
          <h2>Conversation</h2>
          {canPlay && (
            <button
              className="link"
              disabled={listening || busy}
              onClick={play}
            >
              {speaking ? <Square size={14} /> : <Volume2 size={16} />}
              {speaking ? "Stop playback" : "Read last reply"}
            </button>
          )}
        </header>
        <div role="log" aria-live="polite" className="chatbody" ref={box}>
          {events.length ? (
            <Transcript events={events} customer={visit.name} />
          ) : (
            <div className="empty">
              <MessagesSquare size={32} strokeWidth={1.6} />
              <h3>
                {blocked
                  ? "No conversation history"
                  : "Ready to call " + visit.name.split(" ")[0] + "?"}
              </h3>
              <p>
                {blocked
                  ? "There are no messages for this visit."
                  : "Start a call or type a customer reply below."}
              </p>
            </div>
          )}
          {busy && <p className="processing">Updating conversation…</p>}
        </div>
        {speech && (
          <p role="status" className="speech-status">
            {speech}
          </p>
        )}
        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            if (text.trim()) void send("text", text);
          }}
        >
          <input
            aria-label="Customer reply"
            disabled={busy || listening}
            maxLength={500}
            value={text}
            placeholder={listening ? "Listening…" : "Type a customer reply…"}
            onChange={(e) => setText(e.target.value)}
          />
          {Recognition && (
            <>
              <select
                aria-label="Microphone language"
                title="Microphone language"
                disabled={listening || busy}
                value={lang}
                onChange={(e) => setLanguage(e.target.value)}
              >
                <option value="en-IN">English</option>
                <option value="hi-IN">Hindi</option>
              </select>
              <button
                type="button"
                title={listening ? "Stop recording" : "Voice input"}
                aria-label={listening ? "Stop recording" : "Voice input"}
                aria-pressed={listening}
                disabled={busy}
                className="icon"
                onClick={record}
              >
                {listening ? <Square size={16} /> : <Mic size={18} />}
              </button>
            </>
          )}
          <button
            className="primary"
            aria-label="Send reply"
            disabled={busy || listening || !text.trim()}
          >
            <Send size={17} />
          </button>
        </form>
      </section>
    </div>
  );
}
