import { useId, useState } from "react";
import { cx } from "../ui/cx.js";

/** A chart's frame: title, optional subtitle, a "Table view" switch (the accessible twin of every chart),
 *  and a dimmed state while new data loads (the previous render stays put: no skeleton, no layout jump). */
export default function ChartCard({ title, subtitle, table, loading, className, headingLevel = 3, children }) {
  const id = useId();
  const [asTable, setAsTable] = useState(false);
  const Heading = `h${headingLevel}`;
  return (
    <figure className={cx("rounded-lg bg-cream-50 p-5 shadow-soft sm:p-6", className)} aria-labelledby={id}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <Heading id={id} className="text-2xl leading-tight">{title}</Heading>
          {subtitle && <figcaption className="mt-1 text-sm text-ink-soft">{subtitle}</figcaption>}
        </div>
        {table && (
          <button
            type="button"
            aria-pressed={asTable}
            onClick={() => setAsTable((v) => !v)}
            className="min-h-[44px] shrink-0 rounded-full border border-control px-4 text-sm font-medium hover:bg-cream-100 aria-pressed:bg-ink aria-pressed:text-cream-50"
          >
            {asTable ? "Show chart" : "Table view"}
          </button>
        )}
      </div>
      <div className={cx("mt-4 transition-opacity", loading && "opacity-60")} aria-busy={loading || undefined}>
        {asTable && table ? <DataTable {...table} caption={title} /> : children}
      </div>
    </figure>
  );
}

export function DataTable({ columns, rows, caption, className }) {
  return (
    <div className={cx("overflow-x-auto", className)} tabIndex={0} role="region" aria-label={`${caption}: table view`}>
      <table className="w-full min-w-[300px] text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="text-ink-soft">{columns.map((c) => <th key={c} scope="col" className="pb-2 pr-4 font-medium">{c}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-t border-peach-500/60">
              {r.map((cell, j) => j === 0
                ? <th key={j} scope="row" className="py-2 pr-4 font-medium">{cell}</th>
                : <td key={j} className="py-2 pr-4 tabular-nums">{cell}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
