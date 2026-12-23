import { useCallback, useEffect, useRef, useState } from "react";
import ChartCard from "../../components/charts/ChartCard.jsx";
import HBars from "../../components/charts/HBars.jsx";
import AiLabel from "../../components/ai/AiLabel.jsx";
import { Quote, SENTIMENT } from "../../components/ai/Evidence.jsx";
import { Badge, Button, Card, InlineError, LoadingState, Select } from "../../components/ui";
import { api } from "../../lib/api.js";
import { useOutletContext } from "react-router-dom";

const pct = (v) => `${Math.round(v * 100)}%`;

/** Auto-themes: what are people actually talking about? */
export default function Themes() {
  const { status } = useOutletContext();
  const [product, setProduct] = useState("");
  const [skin, setSkin] = useState("");
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState(null);
  const ticket = useRef(0);

  const run = useCallback(async (refresh = false) => {
    const t = ++ticket.current;
    setBusy(true); setError(null);
    try {
      const d = await api.post("/ai/themes", { product_id: product ? Number(product) : null, skin_type: skin || null, refresh });
      if (t === ticket.current) setData(d);
    } catch (e) {
      if (t === ticket.current) setError(e.message);
    } finally {
      if (t === ticket.current) setBusy(false);
    }
  }, [product, skin]);

  useEffect(() => { run(); /* once on opening; changing a picker waits for the button */ // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="space-y-6">
      <Card variant="flat" title="What are people saying?" headingLevel={2}>
        <p className="text-ink-soft">Gemini reads the consumer comments and groups them into themes. The counts, ratings and quotes beside each theme come from the database, not from the AI.</p>
        <form className="mt-4 grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end" onSubmit={(e) => { e.preventDefault(); run(); }}>
          <Select label="Product" value={product} onChange={setProduct} placeholder="All products"
            options={(status?.products ?? []).map((p) => ({ value: String(p.id), label: p.name }))} />
          <Select label="Skin type" value={skin} onChange={setSkin} placeholder="All skin types"
            options={(status?.skin_types ?? []).map((s) => ({ value: s, label: s[0].toUpperCase() + s.slice(1) }))} />
          <Button type="submit" loading={busy}>Find themes</Button>
        </form>
      </Card>

      <InlineError onRetry={() => run()}>{error}</InlineError>
      {busy && !data && <LoadingState className="min-h-[30vh]" label="Reading the comments" hint="Gemini can take up to a minute when it is busy. If it can't answer, you'll get a saved or rule-based result instead." />}

      {data && (
        <div className={busy ? "space-y-6 opacity-60 transition-opacity" : "space-y-6 transition-opacity"} aria-busy={busy}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-3xl">Themes in {data.scope.label}</h2>
              <p className="mt-1 text-sm text-ink-soft">
                {data.analysed < data.scope.comments_in_scope
                  ? `Read ${data.analysed} of ${data.scope.comments_in_scope} comments (a balanced sample across 1 to 5 stars).`
                  : `Read all ${data.analysed} comments.`} {data.method}
              </p>
            </div>
            <Button size="sm" variant="secondary" onClick={() => run(true)} disabled={busy}>Run again</Button>
          </div>
          <AiLabel meta={data.meta} />

          {data.themes.length === 0 && <Card variant="flat"><p>Not enough comments to find themes for this selection.</p></Card>}

          {data.themes.length > 1 && (
            <ChartCard title="How common is each theme?" subtitle="Share of the comments read that mention it" loading={busy}
              table={{ columns: ["Theme", "Comments", "Share", "Average rating"], rows: data.themes.map((t) => [t.name, t.mentions, pct(t.share), t.avg_rating ?? "–"]) }}>
              <HBars ariaLabel="Share of comments by theme" valueName="of comments" labelWidth="minmax(6.5rem, 32%)" max={Math.max(...data.themes.map((t) => t.share)) / 0.7} format={pct}
                rows={data.themes.map((t) => ({ key: t.name, label: t.name, value: t.share, detail: `n=${t.mentions}` }))} />
            </ChartCard>
          )}

          <ul className="grid gap-4 lg:grid-cols-2">
            {data.themes.map((t) => {
              const s = SENTIMENT[t.sentiment] ?? SENTIMENT.neutral;
              return (
                <li key={t.name}>
                  <Card variant="solid" className="h-full">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={s.tone}><span aria-hidden="true">{s.glyph}</span> {s.label}</Badge>
                      <Badge>{t.mentions} comments · {pct(t.share)}</Badge>
                      {t.avg_rating != null && <Badge>Average {t.avg_rating.toFixed(1)}/5 stars</Badge>}
                    </div>
                    <h3 className="mt-3 text-2xl">{t.name}</h3>
                    <p className="mt-1">{t.summary}</p>
                    {t.skew && (
                      <p className="mt-2 text-sm text-ink-soft">
                        {pct(t.skew.share)} of these comments come from {t.skew.skin_type}-skin consumers, who are {pct(t.skew.baseline)} of the comments read.
                      </p>
                    )}
                    {t.rating_check && <p role="note" className="mt-2 rounded-md bg-peach-100 p-3 text-sm">{t.rating_check}</p>}
                    <h4 className="mt-4 text-sm font-semibold uppercase tracking-wide text-ink-soft">Supporting quotes</h4>
                    <div className="mt-2 space-y-2">{t.quotes.map((q) => <Quote key={q.ref} q={q} />)}</div>
                  </Card>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}
