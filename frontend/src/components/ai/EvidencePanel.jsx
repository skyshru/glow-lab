import { Quote } from "./Evidence.jsx";

export const pct = (v) => `${Math.round(v * 100)}%`;
export const PROP_WORD = { viscosity: "viscosity", oil_water_ratio: "oil phase", fragrance_level: "fragrance level", ph: "pH" };
const linkText = (l) => `${PROP_WORD[l.property]} ${l.direction > 0 ? "↑ makes people say it more" : "↓ makes people say it more"} (strength ${l.weight} of 1)`;

/** The evidence behind one suggested tweak: the words, their numbers, real comments and the formulation cautions. Always visible. */
export default function EvidencePanel({ rec: r, index: i, reviews, productName }) {
  return (
    <div className="mt-6 rounded-lg bg-peach-100 p-4 sm:p-5">
      <h4 className="text-xl">Evidence</h4>
      <p className="text-sm text-ink-soft">From the {reviews} reviews of {productName}. Each word below is linked to {PROP_WORD[r.property]} in the vocabulary.</p>
      <div className="mt-3 overflow-x-auto" tabIndex={0} role="region" aria-label={`Evidence table for suggestion ${i + 1}`}>
        <table className="w-full min-w-[34rem] text-left text-sm">
          <caption className="sr-only">Words that support this suggestion</caption>
          <thead><tr className="text-ink-soft">
            <th scope="col" className="pb-2 pr-3 font-medium">Word</th><th scope="col" className="pb-2 pr-3 font-medium">Used in</th>
            <th scope="col" className="pb-2 pr-3 font-medium">Stars with / without</th><th scope="col" className="pb-2 font-medium">Vocabulary link</th>
          </tr></thead>
          <tbody>
            {[...r.drivers.map((d) => ({ ...d, kind: "supports" })), ...r.tradeoffs.map((d) => ({ ...d, kind: "trade-off" }))].map((d) => (
              <tr key={d.term + d.kind} className="border-t border-peach-500/60 align-top">
                <th scope="row" className="py-2 pr-3 font-medium">“{d.term}”<span className="block text-xs font-normal text-ink-soft">{d.kind === "supports" ? "supports this change" : "could be affected (trade-off)"}</span></th>
                <td className="py-2 pr-3 tabular-nums">{pct(d.prevalence)} of reviews<span className="block text-xs text-ink-soft">{d.n} reviews</span></td>
                <td className="py-2 pr-3 tabular-nums">{d.avg_with.toFixed(1)} / {d.avg_without.toFixed(1)}<span className="block text-xs text-ink-soft">{d.gap > 0 ? "+" : ""}{d.gap.toFixed(1)} stars</span></td>
                <td className="py-2">{linkText(d.link)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h5 className="mt-4 text-sm font-semibold uppercase tracking-wide text-ink-soft">Real comments</h5>
      <div className="mt-2 grid gap-2 lg:grid-cols-2">
        {r.drivers.slice(0, 2).flatMap((d) => d.quotes.slice(0, 1)).map((q) => <Quote key={q.ref} q={q} />)}
      </div>
      <h5 className="mt-4 text-sm font-semibold uppercase tracking-wide text-ink-soft">Before you change anything</h5>
      <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">
        {r.cautions.map((c) => <li key={c.text}>{c.text} <span className="text-ink-soft">({c.source})</span></li>)}
      </ul>
    </div>
  );
}
