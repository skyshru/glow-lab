import useTip from "./useTip.jsx";

const STEP = { definitely: 5, probably: 4, not_sure: 3, probably_not: 2, no: 1 };
const LIGHT_TEXT = new Set([3, 4, 5]); // ramp steps dark enough for cream text (checked in scripts/contrast.py)

/** One whole split into ordered parts (purchase intent). Ordinal ramp: darker = more positive.
 *  28px tall blocks with a 2px gap, share printed inside where it fits, legend of names below. */
export default function StackedBar({ parts, ariaLabel }) {
  const { box, show, hide, node } = useTip();
  const total = parts.reduce((a, p) => a + p.count, 0);
  if (!total) return <p className="text-ink-soft">No answers yet.</p>;
  return (
    <div ref={box} className="relative">
      {node}
      <div className="flex gap-[2px]" role="group" aria-label={ariaLabel}>
        {parts.filter((p) => p.count > 0).map((p) => {
          const share = p.count / total, step = STEP[p.value];
          const tip = { title: p.label, rows: [{ label: "of answers", value: `${Math.round(share * 100)}%` }, { label: "people", value: p.count }] };
          return (
            <div
              key={p.value} tabIndex={0} role="img" aria-label={`${p.label}: ${Math.round(share * 100)}% (${p.count})`}
              className="flex h-7 items-center overflow-visible rounded-[4px] px-2 text-xs font-semibold tabular-nums hover:brightness-110"
              style={{ flexGrow: p.count, flexBasis: 0, minWidth: 0, background: `var(--chart-ord-${step})`, color: LIGHT_TEXT.has(step) ? "var(--cream-50)" : "var(--chart-label-dark)" }}
              onPointerMove={(e) => show(e, tip)} onPointerLeave={hide} onFocus={(e) => show(e, tip)} onBlur={hide}
            >
              {share >= 0.09 && `${Math.round(share * 100)}%`}
            </div>
          );
        })}
      </div>
      <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm text-ink-soft">
        {parts.map((p) => (
          <li key={p.value} className="flex items-center gap-2">
            <span aria-hidden="true" className="h-3 w-3 rounded-[3px]" style={{ background: `var(--chart-ord-${STEP[p.value]})` }} />{p.label}
          </li>
        ))}
      </ul>
    </div>
  );
}
