import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, EmptyState, ErrorState, LoadingState } from "../../components/ui";
import StatusButtons from "../../components/scientist/StatusButtons.jsx";
import { useLoad } from "../../hooks/useLoad.js";
import { api } from "../../lib/api.js";

const pct = (v) => `${Math.round(v * 100)}%`;
export const tweakId = (key) => `tweak-${key.replace(/:/g, "-")}`;
const FILTERS = [{ id: "all", label: "All" }, { id: "new", label: "Not reviewed" }, { id: "tested", label: "Tested" }, { id: "adopted", label: "Adopted" }, { id: "rejected", label: "Rejected" }];

/** Scientist home: every recommended formula tweak ("insight") in one list, with the team's decision on each. */
export default function Board() {
  const { data, error, loading, reload, setData } = useLoad(() => api.get("/scientist/insights"), []);
  const [filter, setFilter] = useState("all");

  const merge = (key) => (res) => setData((d) => ({
    ...d,
    items: d.items.map((it) => (it.key === key ? { ...it, ...res } : it)),
    counts: (() => {
      const next = d.items.map((it) => (it.key === key ? res.status : it.status));
      return Object.fromEntries(["new", "tested", "adopted", "rejected"].map((s) => [s, next.filter((x) => x === s).length]));
    })(),
  }));

  // the single best place to begin: the strongest insight nobody has looked at yet
  const startKey = useMemo(() => data?.items.find((it) => it.status === "new")?.key, [data]);
  const shown = useMemo(() => (data ? data.items.filter((it) => filter === "all" || it.status === filter) : []), [data, filter]);
  const groups = useMemo(() => (data ? data.products.map((p) => ({ ...p, items: shown.filter((it) => it.product.id === p.id) })).filter((g) => g.items.length) : []), [data, shown]);

  return (
    <div className="space-y-8 pb-12">
      <header className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Scientist</p>
        <h1 className="text-5xl sm:text-6xl">Insight board</h1>
        <p className="max-w-2xl text-lg text-ink-soft">
          Every formula tweak the consumer data points to, strongest evidence first. Mark each one Tested, Adopted or Rejected so the team can see what has been decided.
        </p>
      </header>

      {loading && <LoadingState label="Reading the insights" />}
      {error && <ErrorState title="We couldn't load the insights" message={error} onRetry={reload} />}

      {data && data.total === 0 && (
        <EmptyState title="No formula tweaks stand out yet"
          action={<Button as={Link} to="/ai">Explore Glow AI</Button>}>
          The consumer words don't pull on star ratings strongly enough to suggest a change. More reviews or a new study may change that.
        </EmptyState>
      )}

      {data && data.total > 0 && (
        <>
          <div role="group" aria-label="Show insights by decision" className="flex flex-wrap items-center gap-2">
            {FILTERS.map((f) => {
              const n = f.id === "all" ? data.total : data.counts[f.id];
              const on = filter === f.id;
              return (
                <button key={f.id} type="button" aria-pressed={on} onClick={() => setFilter(f.id)}
                  className={`inline-flex min-h-[44px] items-center gap-2 rounded-full px-4 text-sm font-medium ${on ? "bg-ink text-cream-50" : "border border-control bg-cream-50 hover:bg-cream-100"}`}>
                  {f.label} <span className="tabular-nums opacity-80">{n}</span>
                </button>
              );
            })}
          </div>
          <p className="sr-only" role="status">{shown.length} {shown.length === 1 ? "insight" : "insights"} shown.</p>

          {groups.length === 0 && (
            <EmptyState title={`Nothing is marked “${FILTERS.find((f) => f.id === filter).label}” yet`} action={<Button variant="secondary" onClick={() => setFilter("all")}>Show all insights</Button>}>
              Pick another filter, or open an insight and press a decision button.
            </EmptyState>
          )}

          {groups.map((g) => (
            <section key={g.id} aria-labelledby={`p${g.id}`} className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 id={`p${g.id}`} className="text-3xl">{g.name}</h2>
                  <p className="text-sm text-ink-soft"><span className="capitalize">{g.category}</span> · {g.items.length} {g.items.length === 1 ? "insight" : "insights"}</p>
                </div>
                <Button as={Link} to={`/scientist/brief/${g.id}`} variant="gold">Create Insight Brief</Button>
              </div>
              <ul className="space-y-4">
                {g.items.map((it) => (
                  <li key={it.key}>
                    <Card variant="solid" className="space-y-4">
                      <div className="flex flex-wrap items-center gap-2">
                        {it.key === startKey && <Badge tone="success">Start here: strongest evidence not yet reviewed</Badge>}
                        <Badge tone="gold">{it.label}: {it.direction === "decrease" ? "lower" : "raise"}</Badge>
                        <Badge>Confidence {it.confidence.score}/100 · {it.confidence.level}</Badge>
                      </div>
                      <h3 className="text-2xl sm:text-3xl">{it.headline}</h3>
                      {it.because && (
                        <p className="text-ink-soft">
                          Because “{it.because.word}” is used in {pct(it.because.prevalence)} of {it.reviews} reviews, and reviews with it average {it.because.avg_with.toFixed(1)} stars
                          against {it.because.avg_without.toFixed(1)} without it.{" "}
                          <Link to={`/scientist/brief/${it.product.id}#${tweakId(it.key)}`} className="inline-flex min-h-[44px] items-center font-medium text-ink underline underline-offset-4">See the full evidence</Link>
                        </p>
                      )}
                      <StatusButtons insight={it} onSaved={merge(it.key)} />
                    </Card>
                  </li>
                ))}
              </ul>
            </section>
          ))}

          {data.past.length > 0 && filter === "all" && (
            <section aria-labelledby="past" className="space-y-3">
              <h2 id="past" className="text-3xl">Earlier decisions</h2>
              <p className="text-ink-soft">The data no longer points to these tweaks, but the decision is kept.</p>
              <ul className="space-y-3">
                {data.past.map((p) => (
                  <li key={p.key}><Card variant="flat"><p className="font-medium">{p.product.name}: {p.headline}</p>
                    <p className="mt-1 text-sm text-ink-soft">{p.status_label}{p.note ? ` · “${p.note}”` : ""}</p></Card></li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
