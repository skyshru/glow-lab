/** Pick which study the whole dashboard is about (or all of them). One click. */
export default function StudyTabs({ studies, current, onSelect }) {
  const tabs = [{ id: null, label: "All studies" }, ...studies];
  return (
    <nav aria-label="Study" className="flex flex-wrap gap-2">
      {tabs.map((t) => {
        const on = (current ?? null) === t.id;
        return (
          <button
            key={t.id ?? "all"} type="button" aria-current={on ? "page" : undefined} onClick={() => onSelect(t.id)}
            className={`min-h-[44px] rounded-full border px-5 text-sm font-medium transition ${on ? "border-ink bg-ink text-cream-50" : "border-control bg-cream-50 hover:bg-cream-100"}`}
          >
            {t.label}{t.status === "closed" ? " (closed)" : ""}
          </button>
        );
      })}
    </nav>
  );
}
