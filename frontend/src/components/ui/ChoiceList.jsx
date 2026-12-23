import { useId } from "react";
import { cx } from "./cx.js";

/** Pick exactly one. Big full-width options (60px+), radio inputs underneath so keyboard and screen readers work. */
export default function ChoiceList({ legend, hideLegend = false, options, value, onChange, className }) {
  const name = useId();
  return (
    <fieldset className={cx("w-full", className)}>
      {legend && <legend className={hideLegend ? "sr-only" : "mb-3 font-medium"}>{legend}</legend>}
      <div className="grid gap-3">
        {options.map((o) => {
          const on = value === o.value;
          return (
            <label key={o.value} className="relative block cursor-pointer">
              <input type="radio" name={name} value={o.value} checked={on} onChange={() => onChange(o.value)} className="peer sr-only" />
              <span
                className={cx(
                  "flex min-h-[60px] items-center justify-between gap-3 rounded-md border bg-cream-50 px-5 py-3 text-lg transition",
                  "border-control hover:bg-cream-100",
                  "peer-focus-visible:outline peer-focus-visible:outline-[3px] peer-focus-visible:outline-offset-4 peer-focus-visible:outline-ink",
                  on && "border-[3px] border-ink bg-peach-200 font-medium"
                )}
              >
                <span>{o.label}</span>
                <span
                  aria-hidden="true"
                  className={cx(
                    "flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 border-control text-sm",
                    on && "border-ink bg-ink text-cream-50"
                  )}
                >
                  {on ? "✓" : ""}
                </span>
              </span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
