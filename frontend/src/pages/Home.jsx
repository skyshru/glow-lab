import { Link } from "react-router-dom";
import { Button, Card } from "../components/ui";
import { ROLES } from "../lib/roles.js";

export default function Home() {
  return (
    <div className="mx-auto max-w-3xl space-y-10 pt-4">
      <header className="text-center">
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Consumer Insights</p>
        <h1 className="mt-3 text-5xl sm:text-7xl">Hello Glow Lab</h1>
        <p className="mx-auto mt-4 max-w-lg text-lg text-ink-soft">From consumer voice to formulation-ready insight.</p>
      </header>

      <ul className="grid gap-4 sm:grid-cols-3">
        {ROLES.map((r) => (
          <li key={r.id}>
            <Card variant="solid" className="flex h-full flex-col">
              <h2 className="text-2xl">{r.label}</h2>
              <p className="mt-2 flex-1 text-ink-soft">{r.blurb}</p>
              <Button as={Link} to={r.home} className="mt-5" aria-label={`Enter as ${r.label}`}>Enter</Button>
            </Card>
          </li>
        ))}
      </ul>

      <p className="text-center text-ink-soft">Demoing? Use the <strong className="font-semibold text-ink">Demo role</strong> switcher in the top bar to jump between the three roles at any time.</p>

      <Card variant="peach" className="flex flex-col items-start gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl">Glow AI</h2>
          <p className="mt-1 text-ink-soft">Themes in the comments, formula ideas from consumer words, and Ask Glow. Every answer shows its evidence.</p>
        </div>
        <Button as={Link} to="/ai" className="shrink-0">Open Glow AI</Button>
      </Card>
    </div>
  );
}
