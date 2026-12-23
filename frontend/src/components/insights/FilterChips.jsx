/** A row of toggle chips (several can be on). Each chip is a button with aria-pressed, 40px tall. */
export default function FilterChips({ legend, options, selected, onToggle, showCounts = true }) {
  return (
    <fieldset className="min-w-0">
      <legend className="mb-1.5 text-sm font-medium text-ink-soft">{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => {
          const on = selected.includes(o.value);
          return (
            <button
              key={o.value} type="button" aria-pressed={on} onClick={() => onToggle(o.value)}
              className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-full border px-4 text-sm transition ${
                on ? "border-ink bg-ink text-cream-50" : "border-control bg-cream-50 hover:bg-cream-100"}`}
            >
              {on && <span aria-hidden="true">✓</span>}
              {o.label}
              {showCounts && o.count != null && <span className={on ? "text-cream-100/80" : "text-ink-soft"}>{o.count}</span>}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}
