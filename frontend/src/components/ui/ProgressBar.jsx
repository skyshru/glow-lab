import { useId } from "react";
import { cx } from "./cx.js";

/** value is 0..max. Pass `valueLabel` for text like "Question 3 of 8". */
export default function ProgressBar({ label, value, max = 100, valueLabel, className }) {
  const id = useId();
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className={cx("w-full", className)}>
      <div className="mb-2 flex items-baseline justify-between gap-4 text-sm">
        <span id={id} className="font-medium">{label}</span>
        <span className="text-ink-soft tabular-nums">{valueLabel ?? `${Math.round(pct)}%`}</span>
      </div>
      <div
        role="progressbar"
        aria-labelledby={id}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={value}
        aria-valuetext={valueLabel}
        className="h-3 w-full overflow-hidden rounded-full border border-control bg-peach-500"
      >
        <div
          className="relative h-full rounded-full bg-ink transition-[width] duration-500 ease-out"
          style={{ width: `${pct}%` }}
        >
          {pct > 6 && <span className="absolute right-1 top-1/2 h-1.5 w-1.5 -translate-y-1/2 rounded-full bg-gold-300" />}
        </div>
      </div>
    </div>
  );
}
