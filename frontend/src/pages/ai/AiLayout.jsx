import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { Badge, Button } from "../../components/ui";
import Limitations from "../../components/ai/Limitations.jsx";
import { api } from "../../lib/api.js";

const tab = ({ isActive }) =>
  `inline-flex min-h-[44px] items-center border-b-[3px] px-3 text-[15px] font-medium sm:px-4 sm:text-base ${isActive ? "border-ink text-ink" : "border-transparent text-ink-soft hover:border-control hover:text-ink"}`;

/** Glow AI: three tools that share one status line (is Gemini connected, or are we showing samples?). */
export default function AiLayout() {
  const [status, setStatus] = useState(null);
  const [test, setTest] = useState({ state: "idle" });

  useEffect(() => { api.get("/ai/status").then(setStatus).catch(() => setStatus({ error: true })); }, []);

  const check = async () => {
    setTest({ state: "busy" });
    try {
      const r = await api.post("/ai/test", {});
      setTest({ state: "ok", text: `Connected. Gemini model ${r.model} answered in ${r.seconds} seconds.` });
    } catch (e) {
      setTest({ state: "error", text: e.message });
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 pb-12">
      <header className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Glow AI</p>
        <h1 className="text-5xl sm:text-6xl">From comments to formula ideas</h1>
        <p className="max-w-2xl text-lg text-ink-soft">
          Every answer here shows the evidence behind it: real comments, counts and ratings from the Glow Lab database. Read it, then decide.
        </p>
        {status && !status.error && (
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <Badge tone={status.live ? "success" : "neutral"}>{status.live ? `Gemini connected (${status.model})` : "Sample mode: no Gemini key"}</Badge>
            {status.live
              ? <Button size="sm" variant="secondary" loading={test.state === "busy"} onClick={check}>Check the connection</Button>
              : <span className="text-ink-soft">Add <code>GEMINI_API_KEY</code> to the <code>.env</code> file and restart to switch on live AI. Samples are built from the database by fixed rules.</span>}
            {test.text && <span role="status" className={test.state === "error" ? "text-danger" : "text-success"}>{test.text}</span>}
          </div>
        )}
      </header>
      <nav aria-label="Glow AI tools" className="flex flex-wrap gap-x-2 border-b border-peach-500">
        <NavLink to="/ai" end className={tab}>Themes</NavLink>
        <NavLink to="/ai/formula" className={tab}>Formula ideas</NavLink>
        <NavLink to="/ai/ask" className={tab}>Ask Glow</NavLink>
      </nav>
      <Outlet context={{ status }} />
      <Limitations />
    </div>
  );
}
