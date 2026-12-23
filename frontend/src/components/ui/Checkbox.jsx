import { useId } from "react";
import { cx } from "./cx.js";

/** Single checkbox with a label and optional longer description. */
export default function Checkbox({ checked, onChange, label, description, className }) {
  const id = useId();
  return (
    <label htmlFor={id} className={cx("flex cursor-pointer items-start gap-4", className)}>
      <input id={id} type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="peer sr-only" />
      <span
        aria-hidden="true"
        className={cx(
          "mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border-2 border-control bg-cream-50 text-lg transition",
          "peer-focus-visible:outline peer-focus-visible:outline-[3px] peer-focus-visible:outline-offset-4 peer-focus-visible:outline-ink",
          checked && "border-ink bg-ink text-cream-50"
        )}
      >
        {checked ? "✓" : ""}
      </span>
      <span>
        <span className="block font-medium">{label}</span>
        {description && <span className="mt-1 block text-sm text-ink-soft">{description}</span>}
      </span>
    </label>
  );
}
