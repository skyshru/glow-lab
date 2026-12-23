import { useEffect, useState } from "react";
import { Badge, Button, Card, Checkbox, ChipSelect, ChoiceList, DropletLoader, EmojiRating, Modal, ProgressBar, Slider, TextArea } from "../components/ui";
import { contrastRatio, token } from "../lib/contrast.js";

const SWATCHES = [
  { group: "Peach / nude", items: [
    ["peach-50", "derived"], ["peach-100", "derived"], ["peach-200", "derived"], ["peach-500", "sampled"], ["peach-600", "sampled"],
  ] },
  { group: "Creamy white", items: [["cream-50", "derived"], ["cream-100", "sampled"], ["cream-200", "sampled"]] },
  { group: "Gold flecks", items: [["gold-300", "sampled"], ["gold-400", "sampled"], ["gold-text", "derived"]] },
  { group: "Charts: one series and context", items: [["chart-1", "derived"], ["chart-emphasis", "derived"], ["chart-muted", "derived"]] },
  { group: "Charts: ordinal ramp, low to high", items: [["chart-ord-1", "derived"], ["chart-ord-2", "derived"], ["chart-ord-3", "derived"], ["chart-ord-4", "derived"], ["chart-ord-5", "derived"]] },
  { group: "Caramel to espresso", items: [["caramel", "sampled"], ["control", "sampled"], ["ink-soft", "derived"], ["ink", "derived"]] },
];

// [foreground, background, minimum ratio, description]
const PAIRS = [
  ["ink", "cream-50", 4.5, "Body text on cards"],
  ["ink", "peach-500", 4.5, "Body text on page background"],
  ["ink-soft", "cream-50", 4.5, "Secondary text on cards"],
  ["ink-soft", "peach-500", 4.5, "Secondary text on page background"],
  ["gold-text", "cream-50", 4.5, "Gold label on cards"],
  ["cream-50", "ink", 4.5, "Primary button text"],
  ["ink", "gold-400", 4.5, "Gold button text"],
  ["danger", "cream-50", 4.5, "Error text"],
  ["success", "cream-50", 4.5, "Success text"],
  ["control", "cream-50", 3, "Control outlines (non-text, 3:1)"],
  ["chart-1", "cream-50", 3, "Chart series mark (non-text, 3:1)"],
  ["chart-muted", "cream-50", 3, "Chart context mark (non-text, 3:1)"],
  ["chart-ord-1", "cream-50", 2, "Lightest ramp step (2:1; values are also labelled)"],
];

function Section({ id, title, intro, children }) {
  return (
    <section aria-labelledby={id} className="space-y-5">
      <div>
        <h2 id={id} className="text-3xl sm:text-4xl">{title}</h2>
        {intro && <p className="mt-1 max-w-2xl text-ink-soft">{intro}</p>}
      </div>
      {children}
    </section>
  );
}

export default function Design() {
  const [hex, setHex] = useState({});
  const [slider, setSlider] = useState(6);
  const [rating, setRating] = useState(4);
  const [progress, setProgress] = useState(3);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [choice, setChoice] = useState("probably");
  const [chips, setChips] = useState(["lightweight", "dewy"]);
  const [agree, setAgree] = useState(false);
  const [text, setText] = useState("");

  useEffect(() => {
    const names = new Set(SWATCHES.flatMap((g) => g.items.map(([n]) => n)));
    PAIRS.forEach(([a, b]) => { names.add(a); names.add(b); });
    setHex(Object.fromEntries([...names].map((n) => [n, token(n)])));
  }, []);

  const fakeSave = () => { setLoading(true); setTimeout(() => setLoading(false), 2500); };

  return (
    <div className="space-y-16 pb-16">
      <header className="max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Design system</p>
        <h1 className="mt-2 text-5xl sm:text-6xl">Glow Lab</h1>
        <p className="mt-3 text-lg text-ink-soft">
          Warm peach, creamy white, glassy serum and a few flecks of gold. Every component below is
          reusable and meets WCAG AA contrast.
        </p>
      </header>

      <Section id="colour" title="Colour" intro="Sampled tokens are measured from reference.png. Derived tokens are lightened or darkened from them so text passes contrast.">
        <div className="grid gap-5 sm:grid-cols-2">
          {SWATCHES.map((g) => (
            <Card key={g.group} variant="flat" eyebrow={g.group}>
              <ul className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3">
                {g.items.map(([name, kind]) => (
                  <li key={name}>
                    <div className="h-14 rounded-md border border-control/40" style={{ background: `var(--${name})` }} />
                    <p className="mt-1.5 text-sm font-medium">{name}</p>
                    <p className="text-xs text-ink-soft">{hex[name]} · {kind}</p>
                  </li>
                ))}
              </ul>
            </Card>
          ))}
        </div>
        <Card variant="solid" title="Contrast check" className="overflow-x-auto" tabIndex={0} aria-label="Contrast check table (scrolls sideways on small screens)">
          <table className="w-full min-w-[460px] text-left text-sm">
            <thead>
              <tr className="text-ink-soft">
                <th className="pb-2 font-medium">Pairing</th><th className="pb-2 font-medium">Sample</th>
                <th className="pb-2 font-medium">Ratio</th><th className="pb-2 font-medium">WCAG AA</th>
              </tr>
            </thead>
            <tbody>
              {PAIRS.map(([fg, bg, need, what]) => {
                const ratio = hex[fg] && hex[bg] ? contrastRatio(hex[fg], hex[bg]) : null;
                const pass = ratio !== null && ratio >= need;
                return (
                  <tr key={what} className="border-t border-peach-500/60">
                    <td className="py-2 pr-3">{what}</td>
                    <td className="py-2 pr-3">
                      {need < 4.5 ? (
                        // a mark (bar or outline), not text: shown as a bar on its background
                        <span aria-hidden="true" className="inline-flex items-center rounded px-2 py-2" style={{ background: `var(--${bg})`, border: "1px solid var(--peach-500)" }}>
                          <span className="block h-2 w-8 rounded-full" style={{ background: `var(--${fg})` }} />
                        </span>
                      ) : (
                        <span className="rounded px-2 py-0.5 font-medium" style={{ color: `var(--${fg})`, background: `var(--${bg})`, border: "1px solid var(--peach-500)" }}>Aa</span>
                      )}
                    </td>
                    <td className="py-2 pr-3 tabular-nums">{ratio ? `${ratio.toFixed(2)}:1` : "…"}</td>
                    <td className={`py-2 font-medium ${pass ? "text-success" : "text-danger"}`}>{ratio === null ? "…" : pass ? `✓ Pass (≥ ${need})` : `✗ Fail (needs ${need})`}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Card>
      </Section>

      <Section id="type" title="Typography" intro="Cormorant Garamond for headlines, Inter for body and data. Both are bundled, so they work offline.">
        <Card variant="solid">
          <p className="text-sm text-ink-soft">Display · Cormorant Garamond 600</p>
          <p className="font-display text-5xl font-semibold leading-tight sm:text-6xl">Skin that glows</p>
          <p className="mt-1 font-display text-3xl font-semibold italic text-gold-text">Formulated from listening</p>
          <hr className="my-6 border-peach-500/60" />
          <p className="text-sm text-ink-soft">Body · Inter</p>
          <p className="mt-1 max-w-xl text-base">
            Consumers described the serum as “lightweight but deeply hydrating”. 68% mentioned a
            quick-absorbing finish within two weeks of use.
          </p>
          <p className="mt-3 font-medium tabular-nums">Hydration score <span className="font-display text-2xl font-semibold">8.4</span> / 10</p>
        </Card>
      </Section>

      <Section id="buttons" title="Buttons" intro="Rounded, generous touch targets (48px and up). Loading uses the droplet.">
        <Card variant="solid">
          <div className="flex flex-wrap items-center gap-3">
            <Button>Primary</Button>
            <Button variant="gold">Gold</Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="ghost">Ghost</Button>
            <Button disabled>Disabled</Button>
          </div>
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <Button size="sm">Small</Button>
            <Button size="md">Medium</Button>
            <Button size="lg">Large</Button>
            <Button variant="gold" loading={loading} onClick={fakeSave}>{loading ? "Saving" : "Try loading state"}</Button>
          </div>
        </Card>
      </Section>

      <Section id="cards" title="Cards" intro="Solid, glass, peach and flat. Eyebrow and title are optional.">
        <div className="grid gap-5 sm:grid-cols-2">
          <Card eyebrow="Solid" title="Hydration study">Creamy surface with a soft shadow, for most content.</Card>
          <Card variant="glass" eyebrow="Glass" title="Serum diary">Frosted, for content that floats over the background.</Card>
          <Card variant="peach" eyebrow="Peach" title="Key insight">Warm tint to draw the eye to a highlight.</Card>
          <Card variant="flat" eyebrow="Flat" title="Quiet panel">Outline only, for dense or secondary information.</Card>
        </div>
      </Section>

      <Section id="inputs" title="Survey inputs" intro="Slider, emoji rating and progress bar. All work with keyboard and screen readers.">
        <div className="grid gap-5 lg:grid-cols-2">
          <Card variant="solid" title="Slider">
            <Slider
              label="How hydrated does your skin feel?"
              value={slider} onChange={setSlider} min={0} max={10}
              minLabel="Not at all" maxLabel="Very hydrated"
              valueText={(v) => `${v} out of 10`}
            />
          </Card>
          <Card variant="solid" title="Emoji rating">
            <EmojiRating legend="How do you feel about the texture?" value={rating} onChange={setRating} />
          </Card>
          <Card variant="solid" title="Choice list">
            <ChoiceList legend="Would you buy it?" value={choice} onChange={setChoice}
              options={[{ value: "definitely", label: "Definitely" }, { value: "probably", label: "Probably" }, { value: "no", label: "No" }]} />
          </Card>
          <Card variant="solid" title="Chip select">
            <ChipSelect legend="Which words describe it? Pick up to 3." max={3} value={chips} onChange={setChips}
              options={["lightweight", "dewy", "sticky", "greasy", "absorbs fast", "silky"].map((t) => ({ value: t, label: t[0].toUpperCase() + t.slice(1) }))} />
          </Card>
          <Card variant="solid" title="Checkbox and text area">
            <Checkbox checked={agree} onChange={setAgree} label="I agree" description="Longer explanations sit underneath the label." />
            <TextArea className="mt-5" label="Anything else?" value={text} onChange={setText} rows={3} maxLength={200} />
          </Card>
          <Card variant="solid" title="Badges">
            <div className="flex flex-wrap gap-2"><Badge tone="gold">New</Badge><Badge>In progress</Badge><Badge tone="success">✓ Completed</Badge></div>
          </Card>
          <Card variant="solid" title="Progress bar" className="lg:col-span-2">
            <ProgressBar label="Survey progress" value={progress} max={8} valueLabel={`Question ${progress} of 8`} />
            <div className="mt-4 flex gap-3">
              <Button size="sm" variant="secondary" onClick={() => setProgress((p) => Math.max(0, p - 1))}>Back</Button>
              <Button size="sm" onClick={() => setProgress((p) => Math.min(8, p + 1))}>Next</Button>
            </div>
          </Card>
        </div>
      </Section>

      <Section id="overlay" title="Modal and loader" intro="The modal traps focus, closes with Esc, and returns focus. The loader stills itself if you prefer reduced motion.">
        <div className="grid gap-5 sm:grid-cols-2">
          <Card variant="solid" title="Modal">
            <Button onClick={() => setOpen(true)}>Open modal</Button>
          </Card>
          <Card variant="solid" title="Droplet loader">
            <div className="flex items-end gap-8">
              <DropletLoader size={48} label="Small" />
              <DropletLoader size={72} label="Analysing feedback" />
              <DropletLoader size={104} label="Large" />
            </div>
          </Card>
        </div>
      </Section>

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Publish this study?"
        footer={<>
          <Button variant="ghost" onClick={() => setOpen(false)}>Cancel</Button>
          <Button onClick={() => setOpen(false)}>Publish</Button>
        </>}
      >
        Consumers will be able to start answering straight away. You can close the study at any time.
      </Modal>
    </div>
  );
}
