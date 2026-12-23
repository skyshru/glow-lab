import { useId } from "react";
import { cx } from "./cx.js";

export const DEFAULT_FACES = [
  { value: 1, emoji: "😞", label: "Very unhappy" },
  { value: 2, emoji: "🙁", label: "Unhappy" },
  { value: 3, emoji: "😐", label: "Neutral" },
  { value: 4, emoji: "🙂", label: "Happy" },
  { value: 5, emoji: "😍", label: "Love it" },
];

/** Radio-group emoji rating. Arrow keys move between options. Selection shows a ring AND a text label (not colour alone).
 *  size: md | lg (lg is for one-question-per-screen flows). */
export default function EmojiRating({ legend, hideLegend = false, value, onChange, options = DEFAULT_FACES, size = "md", className }) {
  const name = useId();
  const selected = options.find((o) => o.value === value);
  return (
    <fieldset className={cx("w-full", className)}>
      {legend && <legend className={hideLegend ? "sr-only" : "mb-3 font-medium"}>{legend}</legend>}
      <div
        className={cx("grid gap-2 sm:gap-3", size === "lg" ? "max-w-md" : "max-w-sm", size === "lg" && "mx-auto")}
        style={{ gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` }}
      >
        {options.map((o) => (
          <label key={o.value} className="relative block cursor-pointer">
            <input
              type="radio"
              name={name}
              value={o.value}
              checked={value === o.value}
              onChange={() => onChange(o.value)}
              className="peer sr-only"
            />
            <span
              aria-hidden="true"
              className={cx(
                "flex aspect-square w-full items-center justify-center rounded-full transition",
                size === "lg" ? "text-3xl sm:text-4xl" : "text-2xl sm:text-3xl",
                "border bg-cream-50 border-control hover:-translate-y-0.5 hover:shadow-soft",
                "peer-focus-visible:outline peer-focus-visible:outline-[3px] peer-focus-visible:outline-offset-4 peer-focus-visible:outline-ink",
                value === o.value && "scale-110 border-[3px] border-ink bg-gold-300 shadow-soft"
              )}
            >
              {o.emoji}
            </span>
            <span className="sr-only">{o.label}</span>
          </label>
        ))}
      </div>
      <p className={cx("mt-4 min-h-[1.5rem] text-ink-soft", size === "lg" ? "text-center text-base" : "text-sm")} aria-live="polite">
        {selected ? <>Selected: <span className="font-medium text-ink">{selected.label}</span></> : "Tap a face to rate"}
      </p>
    </fieldset>
  );
}
