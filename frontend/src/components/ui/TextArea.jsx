import { useId } from "react";
import { cx } from "./cx.js";

/** Multi-line text box with an optional label, character counter and an `actions` slot (used for the mic button). */
export default function TextArea({ label, hideLabel = false, value, onChange, maxLength = 600, rows, placeholder, actions, className }) {
  const id = useId();
  return (
    <div className={cx("w-full", className)}>
      {label && <label htmlFor={id} className={hideLabel ? "sr-only" : "mb-2 block font-medium"}>{label}</label>}
      <textarea
        id={id}
        value={value}
        rows={rows ?? 5}
        maxLength={maxLength}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        className="block w-full resize-y rounded-md border border-control bg-cream-50 p-4 text-lg placeholder:text-ink-soft"
      />
      <div className="mt-2 flex items-center justify-between gap-3">
        <div className="min-w-0">{actions}</div>
        <span className="shrink-0 text-sm tabular-nums text-ink-soft" aria-hidden="true">{value.length}/{maxLength}</span>
      </div>
    </div>
  );
}
