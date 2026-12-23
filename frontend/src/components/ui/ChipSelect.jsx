import { useId } from "react";
import { cx } from "./cx.js";

/** Pick several (up to `max`). Chips are checkboxes underneath. Selected chips show a tick as well as a dark fill. */
export default function ChipSelect({ legend, hideLegend = false, options, value = [], onChange, max = 4, className }) {
  const id = useId();
  const toggle = (v) => onChange(value.includes(v) ? value.filter((x) => x !== v) : value.length < max ? [...value, v] : value);
  const full = value.length >= max;
  return (
    <fieldset className={cx("w-full", className)} aria-describedby={`${id}-count`}>
      {legend && <legend className={hideLegend ? "sr-only" : "mb-3 font-medium"}>{legend}</legend>}
      <div className="flex flex-wrap gap-2.5">
        {options.map((o) => {
          const on = value.includes(o.value);
          const blocked = full && !on;
          return (
            <label key={o.value} className={cx("relative", blocked ? "cursor-not-allowed" : "cursor-pointer")} title={o.hint}>
              <input
                type="checkbox"
                checked={on}
                disabled={blocked}
                onChange={() => toggle(o.value)}
                className="peer sr-only"
              />
              <span
                className={cx(
                  "inline-flex min-h-[48px] items-center gap-2 rounded-full border px-5 text-base transition",
                  "peer-focus-visible:outline peer-focus-visible:outline-[3px] peer-focus-visible:outline-offset-4 peer-focus-visible:outline-ink",
                  on ? "border-ink bg-ink text-cream-50" : "border-control bg-cream-50 hover:bg-cream-100",
                  blocked && "opacity-50"
                )}
              >
                {on && <span aria-hidden="true">✓</span>}
                {o.label}
              </span>
            </label>
          );
        })}
      </div>
      <p id={`${id}-count`} className="mt-4 text-sm text-ink-soft" aria-live="polite">
        {value.length} of {max} chosen{full ? ". That's the maximum; untick one to swap." : ""}
      </p>
    </fieldset>
  );
}
