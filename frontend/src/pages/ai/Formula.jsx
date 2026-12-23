import { useCallback, useEffect, useRef, useState } from "react";
import { useOutletContext } from "react-router-dom";
import AiLabel from "../../components/ai/AiLabel.jsx";
import EvidencePanel, { PROP_WORD, pct } from "../../components/ai/EvidencePanel.jsx";
import { ConfidenceMeter, Quote } from "../../components/ai/Evidence.jsx";
import { Badge, Button, Card, InlineError, LoadingState, Select } from "../../components/ui";
import { api } from "../../lib/api.js";


/** Voice-to-Formula: consumer words -> formula properties -> suggested first tweaks, each with its evidence. */
export default function Formula() {
  const { status } = useOutletContext();
  const [product, setProduct] = useState("2");
  const [skin, setSkin] = useState("");
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState(null);
  const ticket = useRef(0);

  const run = useCallback(async (refresh = false) => {
    const t = ++ticket.current;
    setBusy(true); setError(null);
    try {
      const d = await api.post("/ai/formula", { product_id: Number(product), skin_type: skin || null, refresh });
      if (t === ticket.current) setData(d);
    } catch (e) {
      if (t === ticket.current) setError(e.message);
    } finally {
      if (t === ticket.current) setBusy(false);
    }
  }, [product, skin]);

  useEffect(() => { run(); // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="space-y-6">
      <Card variant="flat" title="What could we change in the formula?" headingLevel={2}>
        <p className="text-ink-soft">
          The words consumers use are linked, through the beauty vocabulary, to the four formula properties. We measure how much each word moves star ratings,
          then suggest a first bench trial. Scores and evidence are calculated from the database; Gemini only explains them.
        </p>
        <form className="mt-4 grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end" onSubmit={(e) => { e.preventDefault(); run(); }}>
          <Select label="Product" value={product} onChange={setProduct} options={(status?.products ?? []).map((p) => ({ value: String(p.id), label: p.name }))} />
          <Select label="Skin type" value={skin} onChange={setSkin} placeholder="All skin types"
            options={(status?.skin_types ?? []).map((s) => ({ value: s, label: s[0].toUpperCase() + s.slice(1) }))} />
          <Button type="submit" loading={busy}>Suggest tweaks</Button>
        </form>
      </Card>

      <InlineError onRetry={() => run()}>{error}</InlineError>
      {busy && !data && <LoadingState className="min-h-[30vh]" label="Working out the suggestions" hint="Gemini can take up to a minute when it is busy. If it can't answer, you'll get a saved or rule-based result instead." />}

      {data && (
        <div className={busy ? "space-y-6 opacity-60 transition-opacity" : "space-y-6 transition-opacity"} aria-busy={busy}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-3xl">Suggestions for {data.scope.label}</h2>
              {data.reviews > 0 && <p className="mt-1 text-sm text-ink-soft">Based on {data.reviews} reviews, average {data.avg_rating} stars. Associations in review data, not proof of cause.</p>}
            </div>
            <Button size="sm" variant="secondary" onClick={() => run(true)} disabled={busy}>Run again</Button>
          </div>
          <AiLabel meta={data.meta} />
          {data.summary && <p className="text-lg">{data.summary}</p>}
          {data.recommendations.length === 0 && <Card variant="flat"><p>No formula change stands out for this selection.</p></Card>}

          <ol className="space-y-5">
            {data.recommendations.map((r, i) => (
              <li key={r.property}>
                <Card variant="solid">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone="gold">Suggestion {i + 1}</Badge>
                    <Badge>{r.label}: {r.direction === "decrease" ? "lower" : "raise"}</Badge>
                  </div>
                  <h3 className="mt-3 text-2xl sm:text-3xl">{r.headline}</h3>
                  <p className="mt-2 text-sm text-ink-soft">Now: {r.current_text} · First trial: {r.trial_text}. A starting point to test on the bench, not a prediction.</p>

                  <div className="mt-4 grid gap-5 lg:grid-cols-[minmax(0,16rem)_1fr]">
                    <div>
                      <h4 className="text-sm font-semibold uppercase tracking-wide text-ink-soft">Confidence</h4>
                      <ConfidenceMeter confidence={r.confidence} />
                      <details className="mt-3 text-sm">
                        <summary className="min-h-[44px] cursor-pointer py-2 font-medium">How is this score worked out?</summary>
                        <p className="text-ink-soft">A score for how much evidence backs the suggestion. It is not a probability.</p>
                        <table className="mt-2 w-full text-left">
                          <caption className="sr-only">Parts of the confidence score</caption>
                          <thead><tr className="text-ink-soft"><th scope="col" className="pb-1 font-medium">Part</th><th scope="col" className="pb-1 text-right font-medium">Score</th><th scope="col" className="pb-1 text-right font-medium">Weight</th></tr></thead>
                          <tbody>
                            {r.confidence.parts.map((p) => (
                              <tr key={p.name} className="border-t border-peach-500/60 align-top">
                                <th scope="row" className="py-1.5 pr-2 font-medium">{p.name}<span className="block text-xs font-normal text-ink-soft">{p.note}</span></th>
                                <td className="py-1.5 text-right tabular-nums">{p.value.toFixed(2)}</td>
                                <td className="py-1.5 pl-2 text-right tabular-nums">{pct(p.weight)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </details>
                    </div>
                    <div className="space-y-2">
                      <p>{r.rationale}</p>
                      {r.tradeoff && <p><strong className="font-semibold">Watch out:</strong> {r.tradeoff}</p>}
                      {r.bench_test && <p><strong className="font-semibold">To check it:</strong> {r.bench_test}</p>}
                    </div>
                  </div>

                  <EvidencePanel rec={r} index={i} reviews={data.reviews} productName={data.product.name} />
                </Card>
              </li>
            ))}
          </ol>

          {data.protect?.length > 0 && (
            <Card variant="flat" title="Keep these working" headingLevel={3}>
              <p className="text-ink-soft">Words that go with higher ratings. Changing the properties they depend on could lose them.</p>
              <ul className="mt-2 list-disc space-y-1 pl-5">
                {data.protect.map((p) => <li key={p.term}>“{p.term}”: {pct(p.prevalence)} of reviews, +{p.gap.toFixed(1)} stars{p.properties.length ? `, linked to ${p.properties.map((x) => PROP_WORD[x]).join(" and ")}` : ""}.</li>)}
              </ul>
            </Card>
          )}

          {data.unmapped?.length > 0 && (
            <Card variant="flat" title="Complaints these four properties can't explain" headingLevel={3}>
              {data.unmapped_note && <p>{data.unmapped_note}</p>}
              <p className="text-ink-soft">These words hurt ratings but have no link to viscosity, oil phase, fragrance or pH in the vocabulary, so a different lever (such as filter type or particle size) would be needed.</p>
              <ul className="mt-3 space-y-3">
                {data.unmapped.map((u) => (
                  <li key={u.term}>
                    <p className="font-medium">“{u.term}”: {pct(u.prevalence)} of reviews, {u.gap.toFixed(1)} stars lower</p>
                    <div className="mt-2 grid gap-2 lg:grid-cols-2">{u.quotes.map((q) => <Quote key={q.ref} q={q} />)}</div>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
