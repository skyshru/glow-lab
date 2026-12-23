import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import AiLabel from "../../components/ai/AiLabel.jsx";
import EvidencePanel, { PROP_WORD } from "../../components/ai/EvidencePanel.jsx";
import Limitations from "../../components/ai/Limitations.jsx";
import { ConfidenceMeter, Quote, SENTIMENT } from "../../components/ai/Evidence.jsx";
import StatusButtons from "../../components/scientist/StatusButtons.jsx";
import { Badge, Button, Card, EmptyState, ErrorState, InlineError, LoadingState, Select } from "../../components/ui";
import { useLoad } from "../../hooks/useLoad.js";
import { api } from "../../lib/api.js";
import { tweakId } from "./Board.jsx";

const pct = (v) => `${Math.round(v * 100)}%`;
const cap = (s) => s[0].toUpperCase() + s.slice(1);

/** /scientist/brief: choose a product. /scientist/brief/2: the brief itself (built the moment the page opens). */
export default function Brief() {
  const { productId } = useParams();
  return productId ? <BriefPage key={productId} productId={Number(productId)} /> : <Picker />;
}

function Picker() {
  const { data, error, loading, reload } = useLoad(() => api.get("/scientist/insights"), []);
  return (
    <div className="space-y-8 pb-12">
      <header className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Scientist</p>
        <h1 className="text-5xl sm:text-6xl">Insight Brief</h1>
        <p className="max-w-2xl text-lg text-ink-soft">
          One page per product: the top consumer needs, the evidence, the recommended formula tweaks and the risks. Pick a product and the brief is built straight away. You can download it as a PDF.
        </p>
      </header>
      {loading && <LoadingState label="Loading products" />}
      {error && <ErrorState title="We couldn't load the products" message={error} onRetry={reload} />}
      {data && data.products.length === 0 && <EmptyState title="No products yet">Add products to the database to create a brief.</EmptyState>}
      {data && (
        <ul className="grid gap-4 sm:grid-cols-3">
          {data.products.map((p) => (
            <li key={p.id}>
              <Card className="flex h-full flex-col">
                <h2 className="text-2xl">{p.name}</h2>
                <p className="mt-1 text-sm capitalize text-ink-soft">{p.category} · {p.insights} {p.insights === 1 ? "tweak" : "tweaks"} suggested</p>
                <Button as={Link} to={`/scientist/brief/${p.id}`} className="mt-5" aria-label={`Create Insight Brief for ${p.name}`}>Create Insight Brief</Button>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Long waits (Gemini busy) get a reassuring second line instead of a spinner that seems stuck. */
function useSlow(active, ms = 7000) {
  const [secs, setSecs] = useState(0);
  useEffect(() => {
    setSecs(0);
    if (!active) return undefined;
    const t = setInterval(() => setSecs((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [active]);
  return { slow: secs * 1000 >= ms, secs };
}

function BriefPage({ productId }) {
  const nav = useNavigate();
  const { hash } = useLocation();
  const { data: brief, error, loading, reload, setData } = useLoad(() => api.post("/scientist/brief", { product_id: productId }), [productId]);
  const { data: board } = useLoad(() => api.get("/scientist/insights"), []);
  const { slow, secs } = useSlow(loading);
  const [again, setAgain] = useState({ busy: false, error: null });
  const [pdf, setPdf] = useState({ state: "idle", text: "" });

  // arriving from "See the full evidence": jump to that tweak once the brief is on screen
  useEffect(() => {
    if (!brief || !hash) return;
    const el = document.getElementById(hash.slice(1));
    if (el) { el.scrollIntoView({ block: "start" }); el.focus({ preventScroll: true }); }
  }, [brief, hash]);

  const runAgain = async () => {
    setAgain({ busy: true, error: null });
    try { setData(await api.post("/scientist/brief", { product_id: productId, refresh: true })); setAgain({ busy: false, error: null }); }
    catch (e) { setAgain({ busy: false, error: e.message }); }
  };
  const getPdf = async () => {
    setPdf({ state: "busy", text: "" });
    try { const name = await api.download(`/scientist/brief/${productId}/pdf`, "insight-brief.pdf"); setPdf({ state: "ok", text: `Downloaded ${name}` }); }
    catch (e) { setPdf({ state: "error", text: e.message }); }
  };
  const merge = (key) => (res) => setData((b) => ({ ...b, recommendations: b.recommendations.map((r) => (r.key === key ? { ...r, ...res } : r)) }));

  return (
    <div className="space-y-8 pb-12">
      <p><Link to="/scientist/brief" className="inline-flex min-h-[44px] items-center font-medium underline underline-offset-4">← All products</Link></p>

      {loading && (
        <LoadingState size={88} label="Building the Insight Brief"
          hint={slow ? `Still working (${secs} seconds). Gemini is taking longer than usual: free-tier models are sometimes busy. If it can't answer, the brief uses your saved or rule-based results instead.` : "Reading the comments and working out the evidence."} />
      )}
      {error && <ErrorState title="We couldn't build the brief" message={error} onRetry={reload} action={<Button as={Link} to="/scientist" variant="secondary">Back to the board</Button>} />}

      {brief && (
        <article aria-labelledby="brief-title" className="space-y-10">
          <header className="space-y-4">
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Insight Brief</p>
            <h1 id="brief-title" className="text-5xl sm:text-6xl">{brief.product.name}</h1>
            {brief.enough_data && (
              <p className="text-lg text-ink-soft">
                <span className="capitalize">{brief.product.category}</span> · {brief.reviews} reviews · average {brief.avg_rating.toFixed(1)} stars
                {brief.ratings?.would_repurchase != null && <> · {pct(brief.ratings.would_repurchase)} would buy again</>}
              </p>
            )}
            <div className="flex flex-wrap items-end gap-3">
              {board && <div className="w-full sm:w-64"><Select label="Product" value={String(productId)} onChange={(v) => nav(`/scientist/brief/${v}`)} options={board.products.map((p) => ({ value: String(p.id), label: p.name }))} /></div>}
              <Button onClick={getPdf} loading={pdf.state === "busy"} disabled={!brief.enough_data}>Download PDF</Button>
              {!/No Gemini key/.test(brief.meta.notice ?? "") && (
                <Button variant="secondary" onClick={runAgain} loading={again.busy} disabled={!brief.enough_data}>{brief.meta.source === "sample" ? "Try the AI again" : "Run the AI again"}</Button>
              )}
            </div>
            <p role="status" aria-live="polite" className={pdf.state === "error" ? "sr-only" : "text-sm text-success"}>{pdf.state === "ok" ? pdf.text : ""}</p>
            <InlineError onRetry={getPdf}>{pdf.state === "error" ? pdf.text : null}</InlineError>
            <InlineError onRetry={runAgain}>{again.error}</InlineError>
            <AiLabel meta={brief.meta} />
            {brief.meta.source === "mixed" && <p className="text-sm text-ink-soft">Some sections are AI-generated and some were built by fixed rules. Each section says which.</p>}
          </header>

          {!brief.enough_data && <EmptyState title="Not enough reviews yet">{brief.notice}</EmptyState>}

          {brief.enough_data && (
            <>
              <nav aria-label="Sections of this brief" className="flex flex-wrap gap-2">
                {brief.sections.map((s, i) => (
                  <a key={s.id} href={`#${s.id}`} className="inline-flex min-h-[44px] items-center rounded-full border border-control bg-cream-50 px-4 text-sm font-medium hover:bg-cream-100">{i + 1}. {s.label}</a>
                ))}
              </nav>

              {brief.summary && <p className="max-w-3xl text-xl leading-snug">{brief.summary}</p>}

              <Needs brief={brief} />
              <Evidence brief={brief} />
              <Tweaks brief={brief} onSaved={merge} />
              <Risks brief={brief} />

              <p className="max-w-3xl text-sm text-ink-soft">
                {brief.meta.label}. Confidence scores say how much evidence backs a suggestion; they are not the chance it will work. Always confirm tweaks with a bench trial and a consumer panel.
              </p>
            </>
          )}
        </article>
      )}
    </div>
  );
}

function Section({ id, n, title, intro, badge, children }) {
  return (
    <section id={id} aria-labelledby={`${id}-h`} className="scroll-mt-6 space-y-4">
      <div className="space-y-2">
        <h2 id={`${id}-h`} className="text-4xl">{n}. {title}</h2>
        {intro && <p className="max-w-3xl text-ink-soft">{intro}</p>}
        {badge}
      </div>
      {children}
    </section>
  );
}

const FromDatabase = ({ children = "Calculated from the database. No AI wrote these numbers." }) => <Badge>{children}</Badge>;

function Needs({ brief }) {
  const valued = brief.needs_kind === "valued";
  return (
    <Section id="needs" n={1} title={valued ? "What consumers value most" : "Top consumer needs"}
      intro={(valued ? "No strongly negative themes were found, so these are the most common things consumers talk about. " : "What consumers say is missing or wrong. ") + "Counts and ratings come from the database; the quotes are real comments."}
      badge={<AiLabel meta={{ ...brief.sections_meta.needs, notice: null }} />}>
      {brief.needs.length === 0 && <EmptyState title="No themes found">There are too few comments for this product to group into themes.</EmptyState>}
      <ol className="space-y-4">
        {brief.needs.map((n, i) => {
          const s = SENTIMENT[n.sentiment] ?? SENTIMENT.neutral;
          return (
            <li key={n.name}>
              <Card variant="solid">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="gold">Need {i + 1}</Badge>
                  <Badge tone={s.tone}><span aria-hidden="true">{s.glyph}</span> {s.label}</Badge>
                </div>
                <h3 className="mt-3 text-2xl sm:text-3xl">{n.name}</h3>
                <p className="mt-1 text-sm text-ink-soft">
                  {n.mentions} comments ({pct(n.share)}){n.avg_rating != null && <> · average {n.avg_rating.toFixed(1)} stars</>}
                  {n.skew && <> · most common with {n.skew.skin_type} skin ({pct(n.skew.share)} vs {pct(n.skew.baseline)} of comments)</>}
                </p>
                <p className="mt-2">{n.summary}</p>
                {n.rating_check && <p className="mt-2 text-sm text-danger">{n.rating_check}</p>}
                <div className="mt-3 grid gap-2 lg:grid-cols-2">{n.quotes.map((q) => <Quote key={q.ref} q={q} />)}</div>
              </Card>
            </li>
          );
        })}
      </ol>
      {brief.working_well.length > 0 && (
        <p className="text-ink-soft"><strong className="font-semibold text-ink">Keep these working:</strong> {brief.working_well.map((w) => `${w.name} (${pct(w.share)} of comments)`).join("; ")}.</p>
      )}
    </Section>
  );
}

function Evidence({ brief }) {
  const r = brief.ratings;
  return (
    <Section id="evidence" n={2} title="The evidence" badge={<FromDatabase />}
      intro="A star gap is the average rating of reviews that use a word minus those that don't. The word list is the words that carry the recommendations below.">
      <div className="grid gap-4 lg:grid-cols-[minmax(0,22rem)_1fr]">
        <div className="space-y-4">
        <Card variant="flat">
          <h3 className="text-xl">Average stars by skin type</h3>
          <div className="mt-2 overflow-x-auto" tabIndex={0} role="region" aria-label="Average stars by skin type">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Average star rating by skin type</caption>
              <thead><tr className="text-ink-soft"><th scope="col" className="pb-2 font-medium">Skin type</th><th scope="col" className="pb-2 text-right font-medium">Reviews</th><th scope="col" className="pb-2 text-right font-medium">Stars</th></tr></thead>
              <tbody>
                {r.by_skin_type.map((s) => (
                  <tr key={s.skin_type} className="border-t border-peach-500/60"><th scope="row" className="py-2 font-medium">{cap(s.skin_type)}</th><td className="py-2 text-right tabular-nums">{s.n}</td><td className="py-2 text-right tabular-nums">{s.avg.toFixed(2)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
        {brief.fairness && <Card variant="flat">
          <h3 className="text-xl">Who is in the reviews</h3>
          <p className="mt-1 text-sm text-ink-soft">By skin-tone band. Pooled numbers lean towards the biggest band.</p>
          <div className="mt-2 overflow-x-auto" tabIndex={0} role="region" aria-label="Reviews and average stars by skin-tone band">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Number of reviews, share and average stars by skin-tone band</caption>
              <thead><tr className="text-ink-soft"><th scope="col" className="pb-2 font-medium">Band</th><th scope="col" className="pb-2 text-right font-medium">Reviews</th><th scope="col" className="pb-2 text-right font-medium">Share</th><th scope="col" className="pb-2 text-right font-medium">Stars</th></tr></thead>
              <tbody>
                {(brief.fairness?.bands ?? []).map((b) => (
                  <tr key={b.tone} className="border-t border-peach-500/60"><th scope="row" className="py-2 font-medium">{b.label}</th><td className="py-2 text-right tabular-nums">{b.n}</td><td className="py-2 text-right tabular-nums">{pct(b.share)}</td><td className="py-2 text-right tabular-nums">{b.avg == null ? "–" : b.avg.toFixed(2)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>}
        </div>
        <Card variant="flat">
          <h3 className="text-xl">The words that move ratings</h3>
          <div className="mt-2 overflow-x-auto" tabIndex={0} role="region" aria-label="Words that move ratings">
            <table className="w-full min-w-[32rem] text-left text-sm">
              <caption className="sr-only">Words used in reviews, how often, and their effect on star ratings</caption>
              <thead><tr className="text-ink-soft">
                <th scope="col" className="pb-2 pr-3 font-medium">Word</th><th scope="col" className="pb-2 pr-3 font-medium">Used in</th>
                <th scope="col" className="pb-2 pr-3 font-medium">Stars with / without</th><th scope="col" className="pb-2 pr-3 font-medium">Star gap</th><th scope="col" className="pb-2 font-medium">Points to tweak</th>
              </tr></thead>
              <tbody>
                {brief.words.map((w) => (
                  <tr key={w.word} className="border-t border-peach-500/60 align-top">
                    <th scope="row" className="py-2 pr-3 font-medium">“{w.word}”</th>
                    <td className="py-2 pr-3 tabular-nums">{pct(w.prevalence)}</td>
                    <td className="py-2 pr-3 tabular-nums">{w.avg_with == null ? "–" : `${w.avg_with.toFixed(1)} / ${w.avg_without.toFixed(1)}`}</td>
                    <td className="py-2 pr-3 tabular-nums">{w.gap > 0 ? "+" : ""}{w.gap.toFixed(2)} <span className="text-ink-soft">{w.gap < 0 ? "lower" : "higher"}</span></td>
                    <td className="py-2">{w.lever}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </Section>
  );
}

function Tweaks({ brief, onSaved }) {
  return (
    <Section id="tweaks" n={3} title="Recommended formula tweaks"
      intro="Starting points for a bench trial, strongest evidence first. They are associations in review data, not proof of cause. Mark each one as the team decides."
      badge={<AiLabel meta={{ ...brief.sections_meta.tweaks, notice: null }} />}>
      {brief.recommendations.length === 0 && <EmptyState title="No tweak stands out">The review words show no formula change with enough pull on star ratings.</EmptyState>}
      <ol className="space-y-5">
        {brief.recommendations.map((r, i) => (
          <li key={r.key}>
            <Card variant="solid" id={tweakId(r.key)} tabIndex={-1} className="space-y-4 outline-none scroll-mt-6">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="gold">Tweak {i + 1}</Badge>
                <Badge>{r.label}: {r.direction === "decrease" ? "lower" : "raise"}</Badge>
              </div>
              <h3 className="text-2xl sm:text-3xl">{r.headline}</h3>
              <p className="text-sm text-ink-soft">Now: {r.current_text} · First trial: {r.trial_text}. A starting point to test on the bench, not a prediction.</p>
              <div className="grid gap-5 lg:grid-cols-[minmax(0,16rem)_1fr]">
                <div>
                  <h4 className="text-sm font-semibold uppercase tracking-wide text-ink-soft">Confidence</h4>
                  <ConfidenceMeter confidence={r.confidence} />
                </div>
                <div className="space-y-2">
                  <p>{r.rationale}</p>
                  {r.tradeoff && <p><strong className="font-semibold">Watch out:</strong> {r.tradeoff}</p>}
                  {r.bench_test && <p><strong className="font-semibold">To check it:</strong> {r.bench_test}</p>}
                </div>
              </div>
              <StatusButtons insight={r} onSaved={onSaved(r.key)} />
              <EvidencePanel rec={r} index={i} reviews={brief.reviews} productName={brief.product.name} />
            </Card>
          </li>
        ))}
      </ol>
      {brief.protect?.length > 0 && (
        <p className="text-ink-soft"><strong className="font-semibold text-ink">Words that lift ratings, so handle with care:</strong>{" "}
          {brief.protect.map((p) => `“${p.term}” (${pct(p.prevalence)} of reviews, +${p.gap.toFixed(1)} stars${p.properties.length ? `, linked to ${p.properties.map((x) => PROP_WORD[x]).join(" and ")}` : ""})`).join("; ")}.</p>
      )}
    </Section>
  );
}

function Risks({ brief }) {
  return (
    <Section id="risks" n={4} title="The risks" badge={<FromDatabase>From the database, plus labelled rules of thumb</FromDatabase>}
      intro="What could go wrong, and what this brief cannot see. Each line says where it comes from.">
      <ul className="space-y-3">
        {brief.risks.map((k, i) => (
          <li key={k.title + i}>
            <Card variant="flat">
              {k.kind === "fairness" && <Badge tone="gold" className="mb-2">Skin-tone check</Badge>}
              <h3 className="text-xl">{k.title}</h3>
              <p className="mt-1">{k.text}</p>
              <p className="mt-2 text-sm italic text-ink-soft">Source: {k.source}</p>
            </Card>
          </li>
        ))}
      </ul>
      <Limitations />
    </Section>
  );
}
