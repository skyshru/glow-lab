/** A real comment from the database, with who said it and where it came from (so it can be traced). */
export function Quote({ q }) {
  return (
    <figure className="rounded-md bg-peach-100 p-4">
      <blockquote className="leading-snug">“{q.text}”</blockquote>
      <figcaption className="mt-2 text-sm text-ink-soft">
        {q.rating ? `Rated ${q.rating}/5 · ` : ""}{q.who}{q.product ? ` · ${q.product}` : ""} · {q.source} {q.ref}
      </figcaption>
    </figure>
  );
}

export const SENTIMENT = {
  positive: { tone: "success", glyph: "▲", label: "Positive" },
  negative: { tone: "danger", glyph: "▼", label: "Negative" },
  mixed: { tone: "neutral", glyph: "◆", label: "Mixed" },
  neutral: { tone: "neutral", glyph: "●", label: "Neutral" },
};

/** Score out of 100 with its level in words. The bar is decoration: the number and level carry the meaning. */
export function ConfidenceMeter({ confidence }) {
  return (
    <div>
      <p className="flex items-baseline gap-2">
        <span className="font-display text-4xl font-semibold tabular-nums">{confidence.score}</span>
        <span className="text-sm text-ink-soft">out of 100 · <strong className="font-semibold text-ink">{confidence.level}</strong> confidence</span>
      </p>
      <div aria-hidden="true" className="mt-1 h-2.5 w-full max-w-xs overflow-hidden rounded-full bg-peach-300">
        <div className="h-full rounded-r-full" style={{ width: `${confidence.score}%`, background: "var(--chart-emphasis)" }} />
      </div>
    </div>
  );
}
