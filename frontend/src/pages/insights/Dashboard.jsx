import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import AreaLine from "../../components/charts/AreaLine.jsx";
import ChartCard from "../../components/charts/ChartCard.jsx";
import Heatmap from "../../components/charts/Heatmap.jsx";
import HBars from "../../components/charts/HBars.jsx";
import StackedBar from "../../components/charts/StackedBar.jsx";
import StatTile from "../../components/charts/StatTile.jsx";
import FilterBar from "../../components/insights/FilterBar.jsx";
import Findings from "../../components/insights/Findings.jsx";
import QuestionResults from "../../components/insights/QuestionResults.jsx";
import StudyTabs from "../../components/insights/StudyTabs.jsx";
import { Button, Card, ErrorState, LoadingState } from "../../components/ui";
import { api } from "../../lib/api.js";

const DIMS = ["skin_type", "tone", "age", "region"];
const DIM_TITLE = { skin_type: "skin type", tone: "skin tone", age: "age", region: "region" };
const POLL_MS = 10000;
const pct = (v) => (v == null ? "–" : `${Math.round(v * 100)}%`);

/** The whole dashboard is one URL: study + filters live in the address bar, so any view can be bookmarked or shared. */
export default function Dashboard() {
  const [params, setParams] = useSearchParams();
  const studyId = params.get("study") ? Number(params.get("study")) : null;
  const filters = useMemo(() => Object.fromEntries(DIMS.map((d) => [d, params.getAll(d)])), [params]);
  const query = useMemo(() => {
    const q = new URLSearchParams();
    if (studyId) q.set("study_id", studyId);
    DIMS.forEach((d) => filters[d].forEach((v) => q.append(d, v)));
    return q.toString();
  }, [studyId, filters]);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const latest = useRef(0);

  const load = useCallback(async () => {
    const ticket = ++latest.current;
    setLoading(true);
    try {
      const d = await api.get(`/insights/dashboard?${query}`);
      if (ticket === latest.current) { setData(d); setError(null); }
    } catch (e) {
      if (ticket === latest.current) setError(e.message);
    } finally {
      if (ticket === latest.current) setLoading(false);
    }
  }, [query]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { // live: refresh every 10 seconds while the tab is visible
    const t = setInterval(() => document.visibilityState === "visible" && load(), POLL_MS);
    return () => clearInterval(t);
  }, [load]);

  const update = (mutate) => setParams((prev) => { const next = new URLSearchParams(prev); mutate(next); return next; }, { replace: false });
  const selectStudy = (id) => update((p) => (id ? p.set("study", id) : p.delete("study")));
  const toggle = (dim, value) => update((p) => {
    const have = p.getAll(dim);
    p.delete(dim);
    (have.includes(value) ? have.filter((x) => x !== value) : [...have, value]).forEach((v) => p.append(dim, v));
  });
  const clear = () => update((p) => DIMS.forEach((d) => p.delete(d)));
  const focusSegment = (f) => update((p) => { p.delete(f.dimension); p.append(f.dimension, f.segment); p.set("study", f.study_id); });

  if (!data) {
    return error
      ? <ErrorState title="We couldn't load the dashboard" message={error} onRetry={load} />
      : <LoadingState size={80} label="Loading the dashboard" />;
  }

  const { kpis } = data;
  const single = studyId != null;
  const time = new Date(data.generated_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const exportQuery = (fmt) => `${query}${query ? "&" : ""}format=${fmt}`;

  return (
    <div className="space-y-8 pb-12">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Insights Specialist</p>
          <h1 className="mt-1 text-5xl sm:text-6xl">Live dashboard</h1>
          <p className="mt-2 flex items-center gap-2 text-sm text-ink-soft" role="status">
            <span aria-hidden="true" className="inline-block h-2.5 w-2.5 animate-pulse rounded-full bg-gold-400" />
            Live: refreshes every 10 seconds. Updated {time}.{loading && " Refreshing…"}
          </p>
        </div>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Export results to CSV">
          <Button as="a" variant="secondary" size="sm" href={`/api/insights/export.csv?${exportQuery("long")}`} download>Export CSV: one row per answer</Button>
          {single
            ? <Button as="a" variant="secondary" size="sm" href={`/api/insights/export.csv?${exportQuery("wide")}`} download>Export CSV: one row per person</Button>
            : <Button variant="secondary" size="sm" disabled title="Pick a study first">Export CSV: one row per person</Button>}
        </div>
      </header>

      {error && <p role="alert" className="rounded-md bg-cream-50 p-3 text-danger">{error} Showing the last numbers we had.</p>}

      <StudyTabs studies={data.studies} current={studyId} onSelect={selectStudy} />
      <FilterBar options={data.filter_options} filters={filters} onToggle={toggle} onClear={clear} />

      <div className={loading ? "space-y-8 opacity-70 transition-opacity" : "space-y-8 transition-opacity"} aria-busy={loading}>
        <section aria-label="Key numbers" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatTile hero className="sm:col-span-2 lg:col-span-1" label="People who finished" value={kpis.completed} note={`${kpis.started - kpis.completed} more in progress`} />
          <StatTile label="Response rate" value={pct(kpis.response_rate)} note={`${kpis.completed} of ${kpis.invited} invited`} />
          <StatTile label="Average rating" value={kpis.avg_rating ?? "–"} note={`out of 5, from ${kpis.rating_n} ratings`} />
          <StatTile label="Would buy" value={pct(kpis.would_buy)} note="said definitely or probably" />
        </section>

        {kpis.completed === 0 && (
          <Card variant="flat"><p>No finished responses match these filters yet. Try removing a filter.</p></Card>
        )}

        <Findings findings={data.findings} onFocus={focusSegment} />

        <section aria-labelledby="overview-h" className="space-y-4">
          <h2 id="overview-h" className="text-3xl">Responses and ratings</h2>
          <div className="grid gap-4 lg:grid-cols-5">
            <ChartCard className="lg:col-span-3" title="People finishing each day" subtitle="Last 28 days" loading={loading}
              table={{ columns: ["Day", "People who finished"], rows: data.responses_over_time.map((p) => [p.date, p.count]) }}>
              <AreaLine points={data.responses_over_time} unit="finished" />
            </ChartCard>
            <ChartCard className="lg:col-span-2" title="How people rated it" subtitle="Headline rating, 5 is best" loading={loading}
              table={{ columns: ["Rating", "People"], rows: [...data.rating_distribution].reverse().map((r) => [`${r.value} stars`, r.count]) }}>
              <HBars ariaLabel="Rating distribution" valueName="people" labelWidth="4.5rem"
                max={Math.max(1, ...data.rating_distribution.map((r) => r.count))}
                rows={[...data.rating_distribution].reverse().map((r) => ({ key: r.value, label: `${r.value} ${r.value === 1 ? "star" : "stars"}`, value: r.count, color: `var(--chart-ord-${r.value})` }))} />
            </ChartCard>
          </div>
        </section>

        {!single && data.scorecards.length > 1 && (
          <ChartCard title="Average rating by study" subtitle="Pick a study above to see why" loading={loading}
            table={{ columns: ["Study", "Average rating", "Ratings", "Finished"], rows: data.scorecards.map((s) => [s.label, s.avg_rating ?? "–", s.rating_n, s.completed]) }}>
            <HBars ariaLabel="Average rating by study" valueName="average rating" labelWidth="minmax(9rem, 34%)" max={5} format={(v) => v.toFixed(1)}
              rows={data.scorecards.map((s) => ({ key: `${s.study_id}${s.arm}`, label: s.label, value: s.avg_rating, detail: `n=${s.rating_n}` }))} />
          </ChartCard>
        )}

        {single && data.sensory.length > 0 && (
          <ChartCard title="Sensory profile" loading={loading}
            subtitle={`Average score out of 10. Bar: the people you've selected. Tick: everyone who took this test.`}
            table={{ columns: ["Question", "Selected group", "Everyone", "People"], rows: data.sensory.map((q) => [q.prompt, q.mean ?? "–", q.all_mean ?? "–", q.n]) }}>
            <HBars ariaLabel="Sensory profile" valueName="selected group" markerName="everyone" labelWidth="minmax(10rem, 42%)" max={10} format={(v) => v.toFixed(1)}
              rows={data.sensory.map((q) => ({ key: q.question_id, label: `${q.prompt}${q.arm ? ` (${q.arm})` : ""}`, value: q.mean, marker: q.all_mean, sub: `0 = ${q.min_label}, 10 = ${q.max_label}` }))} />
          </ChartCard>
        )}

        <section aria-labelledby="who-h" className="space-y-4">
          <h2 id="who-h" className="text-3xl">Who likes it</h2>
          <div className="grid gap-4 lg:grid-cols-2">
            {DIMS.map((d) => {
              const rows = data.rating_by_segment[d];
              const any = rows.some((r) => r.selected);
              const n = rows.reduce((a, r) => a + r.n, 0);
              const mean = n ? rows.reduce((a, r) => a + (r.avg ?? 0) * r.n, 0) / n : null;
              return (
                <ChartCard key={d} title={`Average rating by ${DIM_TITLE[d]}`} loading={loading}
                  subtitle={any ? "Highlighted: the groups you've filtered to" : "Dashed line: everyone in this view"}
                  table={{ columns: ["Group", "Average rating", "People"], rows: rows.map((r) => [r.label, r.avg ?? "–", r.n]) }}>
                  <HBars ariaLabel={`Average rating by ${DIM_TITLE[d]}`} valueName="average rating" labelWidth="minmax(7rem, 36%)" max={5} format={(v) => v.toFixed(1)}
                    reference={mean ? { value: mean, label: `Everyone: ${mean.toFixed(1)}` } : undefined}
                    rows={rows.map((r) => ({ key: r.value, label: r.label, value: r.avg, detail: `n=${r.n}`, color: any ? (r.selected ? "var(--chart-emphasis)" : "var(--chart-muted)") : undefined }))} />
                </ChartCard>
              );
            })}
          </div>
        </section>

        {data.heatmap.columns.length > 1 && (
          <ChartCard title="Where each product works best" subtitle="Average rating by skin type. Cells with fewer than 5 people are left blank." loading={loading}
            table={{ columns: ["Skin type", ...data.heatmap.columns.map((c) => c.label)], rows: data.heatmap.rows.map((r) => [r.label, ...r.cells.map((c) => (c.avg == null ? "–" : `${c.avg} (n=${c.n})`))]) }}>
            <Heatmap columns={data.heatmap.columns} rows={data.heatmap.rows} />
          </ChartCard>
        )}

        <section aria-labelledby="say-h" className="space-y-4">
          <h2 id="say-h" className="text-3xl">What people say</h2>
          <div className="grid gap-4 lg:grid-cols-2">
            <ChartCard title="Words people chose" subtitle="Share of people who picked each word" loading={loading}
              table={{ columns: ["Word", "People", "Share"], rows: data.top_words.map((w) => [w.term, w.count, pct(w.share)]) }}>
              {data.top_words.length ? (
                <HBars ariaLabel="Top words" valueName="of people" labelWidth="7.5rem" max={Math.max(0.01, data.top_words[0].share)} format={pct}
                  rows={data.top_words.map((w) => ({ key: w.term, label: w.term, value: w.share, detail: `${w.count}` }))} />
              ) : <p className="text-ink-soft">No words yet.</p>}
            </ChartCard>
            <ChartCard title="Would they buy it?" subtitle="Share of answers; darker means more likely" loading={loading}
              table={{ columns: ["Answer", "People"], rows: data.intent.map((i) => [i.label, i.count]) }}>
              <StackedBar parts={data.intent} ariaLabel="Purchase intent" />
            </ChartCard>
          </div>
          {data.comments.length > 0 && (
            <div className="rounded-lg bg-cream-50 p-5 shadow-soft sm:p-6">
              <h3 className="text-2xl">Latest comments</h3>
              <ul className="mt-3 grid gap-3 lg:grid-cols-2">
                {data.comments.map((c, i) => (
                  <li key={i} className="rounded-md bg-peach-100 p-4">
                    <p>“{c.text}”</p>
                    <p className="mt-2 text-sm text-ink-soft">{c.who} · {c.study}{c.rating ? ` · rated ${c.rating}/5` : ""}{c.via_voice ? " · spoken" : ""}</p>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>

        {single && data.question_results.length > 0 && (
          <section aria-labelledby="q-h" className="space-y-4">
            <h2 id="q-h" className="text-3xl">Question by question</h2>
            <QuestionResults results={data.question_results} />
          </section>
        )}
      </div>
    </div>
  );
}
