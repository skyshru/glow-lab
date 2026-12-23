import { useId } from "react";
import { cx } from "./cx.js";

/** Native select, styled to match. options: [{ value, label }] */
export default function Select({ label, hideLabel = false, value, onChange, options, placeholder, className }) {
  const id = useId();
  return (
    <div className={cx("w-full", className)}>
      <label htmlFor={id} className={hideLabel ? "sr-only" : "mb-1.5 block font-medium"}>{label}</label>
      <select
        id={id} value={value} onChange={(e) => onChange(e.target.value)}
        className="block min-h-[48px] w-full rounded-md border border-control bg-cream-50 px-3 text-base"
      >
        {placeholder && <option value="">{placeholder}</option>}
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </div>
  );
}
