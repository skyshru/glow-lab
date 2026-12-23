import useTip from "./useTip.jsx";

const bin = (avg) => Math.max(0, Math.min(4, Math.floor((avg - 2.5) / 0.4))) + 1; // 2.5 .. 4.5 -> ramp steps 1..5
const LIGHT_TEXT = new Set([3, 4, 5]);
const MIN_N = 5; // below this a cell is shown as "too few"

/** Average rating for each row x column, one-hue sequential ramp (darker = higher). Each cell prints its value,
 *  so colour is never the only channel; n is in the tooltip and table view. */
export default function Heatmap({ columns, rows }) {
  const { box, show, hide, node } = useTip();
  return (
    <div ref={box} className="relative">
      {node}
      <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Average rating heat map, scrolls sideways on small screens">
        <div className="grid min-w-[420px] gap-[2px]" style={{ gridTemplateColumns: `7rem repeat(${columns.length}, minmax(5.5rem, 1fr))` }}>
          <span />
          {columns.map((c) => <span key={c.key} className="px-1 pb-1 text-center text-xs leading-tight text-ink-soft">{c.label}</span>)}
          {rows.map((r) => (
            <div key={r.value} className="contents">
              <span className="flex items-center pr-2 text-sm">{r.label}</span>
              {r.cells.map((cell, i) => {
                const ok = cell.avg != null && cell.n >= MIN_N, step = ok ? bin(cell.avg) : 0;
                const tip = { title: `${r.label} · ${columns[i].label}`, rows: ok ? [{ label: "average rating", value: cell.avg.toFixed(1) }, { label: "people", value: cell.n }] : [{ label: "too few answers", value: `n=${cell.n}` }] };
                return (
                  <div
                    key={i} tabIndex={0} role="img" aria-label={`${r.label}, ${columns[i].label}: ${ok ? `${cell.avg.toFixed(1)} from ${cell.n} people` : "too few answers"}`}
                    className="flex h-11 items-center justify-center rounded-[4px] text-sm font-semibold tabular-nums hover:brightness-110"
                    style={ok ? { background: `var(--chart-ord-${step})`, color: LIGHT_TEXT.has(step) ? "var(--cream-50)" : "var(--chart-label-dark)" } : { background: "var(--cream-200)", color: "var(--ink-soft)", fontWeight: 400 }}
                    onPointerMove={(e) => show(e, tip)} onPointerLeave={hide} onFocus={(e) => show(e, tip)} onBlur={hide}
                  >
                    {ok ? cell.avg.toFixed(1) : "–"}
                  </div>
                );
              })}
            </div>
          ))}
        </div>
      </div>
      <div className="mt-3 flex items-center gap-2 text-xs text-ink-soft" aria-hidden="true">
        <span>Lower rating</span>
        {[1, 2, 3, 4, 5].map((s) => <span key={s} className="h-3 w-7 rounded-[3px]" style={{ background: `var(--chart-ord-${s})` }} />)}
        <span>Higher rating</span>
      </div>
    </div>
  );
}
