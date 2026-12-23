import { useId } from "react";
import { cx } from "./cx.js";

/** Controlled slider. onChange receives a number.
 *  value may be null ("not answered yet"): the handle sits greyed in the middle until the person touches it,
 *  so a required question can tell "chose the middle" from "didn't answer". Native <input type="range">. */
export default function Slider({
  label, value, onChange, min = 0, max = 10, step = 1,
  minLabel, maxLabel, unit = "", valueText, size = "md", hideLabel = false, className,
}) {
  const id = useId();
  const untouched = value == null;
  const shown = untouched ? Math.round((min + max) / 2) : value;
  const pct = untouched ? 0 : ((value - min) / (max - min)) * 100;
  const ensure = () => untouched && onChange(shown);
  return (
    <div className={cx("w-full", className)}>
      <div className={cx("flex items-baseline gap-4", hideLabel ? "justify-center" : "justify-between")}>
        <label htmlFor={id} className={hideLabel ? "sr-only" : "font-medium"}>{label}</label>
        <output htmlFor={id} className={cx("font-display font-semibold tabular-nums", size === "lg" ? "text-6xl" : "text-2xl")}>
          {untouched ? "–" : `${value}${unit}`}
        </output>
      </div>
      <input
        id={id}
        type="range"
        className="glow-range"
        min={min} max={max} step={step} value={shown}
        data-untouched={untouched || undefined}
        style={{ "--fill": `${pct}%` }}
        aria-valuetext={untouched ? "Not answered yet" : valueText ? valueText(value) : undefined}
        onPointerDown={ensure}
        onKeyDown={ensure}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      {(minLabel || maxLabel) && (
        <div className={cx("flex justify-between gap-4 text-ink-soft", size === "lg" ? "text-base" : "text-sm")}>
          <span>{minLabel}</span>
          <span className="text-right">{maxLabel}</span>
        </div>
      )}
      {untouched && size === "lg" && <p className="mt-3 text-center text-sm text-ink-soft">Drag the handle to answer</p>}
    </div>
  );
}
