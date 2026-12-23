import { useEffect, useRef, useState } from "react";
import AiLabel from "../../components/ai/AiLabel.jsx";
import { Quote } from "../../components/ai/Evidence.jsx";
import { Badge, Button, Card, DropletLoader } from "../../components/ui";
import { api } from "../../lib/api.js";

const EXAMPLES = [
  "Why did the serum underperform with oily skin?",
  "Which product and skin-type pairs rate lowest?",
  "What do sensitive-skin consumers say about fragrance?",
  "Why do dry-skin consumers rate the cream so highly?",
];
const TYPE_LABEL = { reviews: "Review ratings", words: "Word counts", vocabulary: "Beauty vocabulary", formula: "Formula attributes", study: "Study results", comment: "Real comment" };

/** The answer text, with each [S3] turned into a button that jumps to that source. */
function AnswerText({ text, msgId }) {
  const jump = (sid) => {
    const el = document.getElementById(`${msgId}-${sid}`);
    el?.scrollIntoView({ block: "center", behavior: "smooth" });
    el?.focus({ preventScroll: true });
  };
  return text.split(/(\[S\d+\])/g).map((part, i) => {
    const m = part.match(/^\[(S\d+)\]$/);
    return m
      ? <button key={i} type="button" onClick={() => jump(m[1])} aria-label={`Source ${m[1]}`}
          className="mx-0.5 inline-flex min-h-[28px] min-w-[28px] items-center justify-center rounded-full border border-control bg-peach-100 px-1.5 align-baseline text-xs font-semibold hover:bg-peach-200">{m[1]}</button>
      : <span key={i}>{part}</span>;
  });
}

function Answer({ m, id }) {
  const a = m.data;
  return (
    <div className="space-y-3">
      <AiLabel meta={a.meta} />
      {a.understood && (a.understood.products.length > 0 || a.understood.group) && (
        <p className="text-sm text-ink-soft">Looked at: {[...a.understood.products, a.understood.group].filter(Boolean).join(" · ")}</p>
      )}
      <p className="text-lg leading-relaxed">{a.answerable ? <AnswerText text={a.answer} msgId={id} /> : a.answer}</p>
      {a.caveats && <p className="text-sm text-ink-soft">{a.caveats}</p>}
      {a.unmatched?.length > 0 && (
        <p role="note" className="rounded-md bg-peach-100 p-3 text-sm">
          Check these figures yourself: {a.unmatched.join(", ")} did not match any source we gave the AI.
        </p>
      )}
      {a.sources.length > 0 && (
        <div className="rounded-lg bg-peach-100 p-4">
          <h3 className="text-xl">Sources</h3>
          <p className="text-sm text-ink-soft">{a.sources.length} of the {a.considered} facts we looked up were used. Nothing outside the database was used.</p>
          <ol className="mt-3 space-y-3">
            {a.sources.map((s) => (
              <li key={s.id} id={`${id}-${s.id}`} tabIndex={-1} className="rounded-md bg-cream-50 p-3 outline-offset-2 target:ring-2">
                <p className="flex flex-wrap items-center gap-2"><Badge tone="gold">{s.id}</Badge><Badge>{TYPE_LABEL[s.type] ?? s.type}</Badge><strong className="font-semibold">{s.title}</strong></p>
                {s.quote ? <div className="mt-2"><Quote q={s.quote} /></div>
                  : <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{s.lines.map((l, i) => <li key={i}>{l}</li>)}</ul>}
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}

/** Ask-Glow: questions answered only from the database, with every claim tied to a source. */
export default function Ask() {
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef(null);

  useEffect(() => { if (msgs.length) end.current?.scrollIntoView({ block: "nearest", behavior: "smooth" }); }, [msgs, busy]);

  const send = async (q) => {
    q = q.trim();
    if (q.length < 3 || busy) return;
    const history = msgs.slice(-4).map((m) => ({ role: m.role, text: m.role === "user" ? m.text : m.data.answer }));
    setMsgs((m) => [...m, { role: "user", text: q }]);
    setText(""); setBusy(true);
    try {
      const data = await api.post("/ai/ask", { question: q, history });
      setMsgs((m) => [...m, { role: "assistant", data }]);
    } catch (e) {
      setMsgs((m) => [...m, { role: "error", text: e.message }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <Card variant="flat" title="Ask Glow" headingLevel={2}>
        <p className="text-ink-soft">Ask about products, skin types, regions or the words consumers use. Answers come only from the Glow Lab database, and every claim points to its source. If the data can't answer, Ask Glow says so.</p>
        {msgs.length === 0 && (
          <div className="mt-4">
            <p className="mb-2 text-sm font-medium">Try one of these</p>
            <ul className="flex flex-wrap gap-2">
              {EXAMPLES.map((q) => (
                <li key={q}><button type="button" onClick={() => send(q)} className="min-h-[44px] rounded-full border border-control bg-cream-50 px-4 text-left text-sm font-medium hover:bg-cream-100">{q}</button></li>
              ))}
            </ul>
          </div>
        )}
      </Card>

      <div aria-live="polite" className="space-y-4">
        {msgs.map((m, i) => m.role === "user" ? (
          <p key={i} className="ml-auto max-w-xl rounded-lg bg-ink px-5 py-3 text-cream-50"><span className="sr-only">You asked: </span>{m.text}</p>
        ) : m.role === "error" ? (
          <p key={i} role="alert" className="rounded-md bg-cream-50 p-3 text-danger">{m.text}</p>
        ) : (
          <Card key={i} variant="solid" className="!p-5 sm:!p-6"><Answer m={m} id={`m${i}`} /></Card>
        ))}
        {busy && <div className="flex items-center gap-3 text-ink-soft"><DropletLoader size={36} label="Looking it up" /></div>}
        <div ref={end} />
      </div>

      <form className="sticky bottom-3 flex gap-2 rounded-lg bg-cream-50 p-3 shadow-soft" onSubmit={(e) => { e.preventDefault(); send(text); }}>
        <label htmlFor="ask-input" className="sr-only">Your question</label>
        <input id="ask-input" value={text} onChange={(e) => setText(e.target.value)} maxLength={400} autoComplete="off"
          placeholder="Ask about products, skin types or what people say…"
          className="min-h-[48px] min-w-0 flex-1 rounded-md border border-control bg-cream-50 px-4 text-base placeholder:text-ink-soft" />
        <Button type="submit" disabled={busy || text.trim().length < 3}>Ask</Button>
      </form>
    </div>
  );
}
