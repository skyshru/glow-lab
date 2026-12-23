import { Badge } from "../ui";
import HBars from "../charts/HBars.jsx";

/** Every question of the selected study, answered at a glance. Shown open, so no extra clicks. */
export default function QuestionResults({ results }) {
  return (
    <ol className="grid gap-4 lg:grid-cols-2">
      {results.map((q) => (
        <li key={q.id} className="rounded-lg bg-cream-50 p-5 shadow-soft">
          <div className="flex flex-wrap items-center gap-2">
            <Badge>Q{q.position}</Badge>
            {q.arm && <Badge tone="gold">{q.arm}</Badge>}
            <span className="text-sm text-ink-soft">{q.n} answers</span>
          </div>
          <h3 className="mt-2 text-xl leading-snug">{q.prompt}</h3>
          <div className="mt-4">
            {(q.kind === "emoji" || q.kind === "slider") && (
              <>
                <p className="mb-2 text-sm text-ink-soft">Average <strong className="text-ink">{q.mean ?? "–"}</strong> {q.kind === "emoji" ? "out of 5" : "out of 10"}</p>
                <HBars ariaLabel={q.prompt} valueName="answers" labelWidth="6.5rem" max={Math.max(1, ...q.distribution.map((d) => d.count))}
                  rows={q.distribution.map((d) => ({ key: d.value, label: d.label, value: d.count }))} />
              </>
            )}
            {(q.kind === "single" || q.kind === "multi") && (
              <HBars ariaLabel={q.prompt} valueName="people" labelWidth="minmax(7rem, 40%)" max={Math.max(1, ...q.options.map((o) => o.count))}
                rows={[...q.options].sort((a, b) => b.count - a.count).map((o) => ({ key: o.value, label: o.label, value: o.count }))} />
            )}
            {q.kind === "text" && (
              q.comments?.length ? (
                <ul className="space-y-2">
                  {q.comments.map((c, i) => (
                    <li key={i} className="rounded-md bg-peach-100 p-3 text-sm">“{c.text}”{c.via_voice && <span className="ml-2 text-ink-soft">(spoken)</span>}</li>
                  ))}
                </ul>
              ) : <p className="text-sm text-ink-soft">No written answers yet.</p>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}
