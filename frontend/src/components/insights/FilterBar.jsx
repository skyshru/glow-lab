import { Button } from "../ui";
import FilterChips from "./FilterChips.jsx";

const TITLES = { skin_type: "Skin type", tone: "Skin tone", age: "Age", region: "Region" };

/** One block above all the charts. Every chart, number and table below re-renders for the same slice. */
export default function FilterBar({ options, filters, onToggle, onClear }) {
  const active = Object.values(filters).reduce((n, v) => n + v.length, 0);
  return (
    <section aria-label="Filters" className="rounded-lg bg-cream-50 p-5 shadow-soft sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl">Filter the results</h2>
        <Button variant="ghost" size="sm" onClick={onClear} disabled={!active}>{active ? `Clear ${active} filter${active > 1 ? "s" : ""}` : "No filters"}</Button>
      </div>
      <p className="mt-1 text-sm text-ink-soft">Numbers show how many people finished a test in each group. Pick several in a row to include all of them.</p>
      <div className="mt-4 grid gap-5 lg:grid-cols-2">
        {Object.keys(TITLES).map((d) => (
          <FilterChips key={d} legend={TITLES[d]} options={options?.[d] ?? []} selected={filters[d]} onToggle={(v) => onToggle(d, v)} />
        ))}
      </div>
    </section>
  );
}
