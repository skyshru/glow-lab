import useTip from "./useTip.jsx";

const ROOM = 0.84; // bars stop at 84% of the track so the value label at the tip always fits

/** Horizontal bars on one baseline. Thin (14px), 4px rounded data-end, square at the baseline, value at the tip.
 *  rows: [{ key, label, sub?, value, detail?, color?, muted?, marker? }]  sub: small note under the label   marker: a tick on the same scale (e.g. everyone's value)
 *  max: the scale's top   format: value -> text
 *  reference: { value, label } draws a dashed line through every row (e.g. everyone's average).
 *  Names and values wear text tokens; only the marks carry colour. */
export default function HBars({ rows, max, format = (v) => v, reference, valueName = "Value", markerName = "All respondents", labelWidth = "9rem", ariaLabel }) {
  const { box, show, hide, node } = useTip();
  const pct = (v) => `${Math.max(0, Math.min(1, v / max)) * ROOM * 100}%`;
  return (
    <div ref={box} className="relative" role="group" aria-label={ariaLabel}>
      {node}
      {reference && (
        <p className="mb-1 flex items-center gap-2 text-xs text-ink-soft">
          <span aria-hidden="true" className="inline-block w-5 border-t-[1.5px] border-dashed border-ink-soft" />{reference.label}
        </p>
      )}
      <div>
        {rows.map((r) => {
          const empty = r.value == null;
          const tip = {
            title: r.label,
            rows: [
              { label: valueName, value: empty ? "No data" : format(r.value) },
              ...(r.marker != null ? [{ label: markerName, value: format(r.marker) }] : []),
              ...(r.sub ? [{ label: r.sub, value: "" }] : []),
              ...(r.detail ? [{ label: r.detail, value: "" }] : []),
            ],
          };
          return (
            <div key={r.key} className="grid items-center" style={{ gridTemplateColumns: `${labelWidth} 1fr` }}>
              <span className="min-w-0 py-1 pr-3 text-sm leading-tight">
                {r.label}{r.sub && <span className="mt-0.5 block text-xs text-ink-soft">{r.sub}</span>}
              </span>
              <div
                tabIndex={0}
                role="img"
                aria-label={`${r.label}: ${empty ? "no data" : format(r.value)}${r.marker != null ? `, ${markerName} ${format(r.marker)}` : ""}${r.sub ? `, ${r.sub}` : ""}${r.detail ? `, ${r.detail}` : ""}`}
                className="group relative h-8 rounded-sm"
                onPointerMove={(e) => show(e, tip)} onPointerLeave={hide} onFocus={(e) => show(e, tip)} onBlur={hide}
              >
                {reference && (
                  <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 border-l-[1.5px] border-dashed border-ink-soft" style={{ left: pct(reference.value) }} />
                )}
                {!empty && (
                  <div
                    className="absolute left-0 top-1/2 h-3.5 -translate-y-1/2 rounded-r-[4px] transition-[width,filter] duration-500 group-hover:brightness-110"
                    style={{ width: pct(r.value), minWidth: r.value > 0 ? 3 : 0, background: r.color ?? (r.muted ? "var(--chart-muted)" : "var(--chart-1)") }}
                  />
                )}
                {r.marker != null && (
                  <div aria-hidden="true" className="absolute top-1/2 h-5 w-[2px] -translate-y-1/2 bg-ink" style={{ left: pct(r.marker) }} />
                )}
                <span className="absolute top-1/2 -translate-y-1/2 whitespace-nowrap pl-2 text-sm font-medium tabular-nums" style={{ left: empty ? 0 : pct(r.value) }}>
                  {empty ? <span className="text-ink-soft">No data</span> : format(r.value)}
                  {r.detail && <span className="ml-2 font-normal text-ink-soft">{r.detail}</span>}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
