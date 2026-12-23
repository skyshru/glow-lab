import { useId } from "react";
import { cx } from "./cx.js";

/** Single-line text field with a visible label (or a hidden one via hideLabel). */
export default function TextInput({ label, hideLabel = false, hint, value, onChange, maxLength = 240, placeholder, className, ...rest }) {
  const id = useId();
  return (
    <div className={cx("w-full", className)}>
      <label htmlFor={id} className={hideLabel ? "sr-only" : "mb-1.5 block font-medium"}>{label}</label>
      {hint && <p id={`${id}-h`} className="mb-1.5 text-sm text-ink-soft">{hint}</p>}
      <input
        id={id} type="text" value={value} maxLength={maxLength} placeholder={placeholder}
        aria-describedby={hint ? `${id}-h` : undefined}
        onChange={(e) => onChange(e.target.value)}
        className="block min-h-[48px] w-full rounded-md border border-control bg-cream-50 px-4 text-base placeholder:text-ink-soft"
        {...rest}
      />
    </div>
  );
}
