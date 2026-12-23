import { Badge } from "../ui";

const ago = (iso) => {
  const mins = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins} min ago`;
  if (mins < 1440) return `${Math.round(mins / 60)} h ago`;
  return `${Math.round(mins / 1440)} days ago`;
};

const Spark = () => (
  <svg aria-hidden="true" viewBox="0 0 24 24" width="14" height="14" fill="currentColor"><path d="M12 2l2.2 6.3L21 10l-6.8 1.7L12 18l-2.2-6.3L3 10l6.8-1.7z" /></svg>
);

/** The label every AI output carries, straight from the server (so no screen can forget it), plus where the answer came from. */
export default function AiLabel({ meta, className = "" }) {
  if (!meta) return null;
  const sample = meta.source === "sample";
  const from = meta.source === "mixed" ? "Part Gemini, part built by fixed rules"
    : meta.source === "live" ? `Gemini (${meta.model}), just now`
    : meta.source === "cached" ? `Gemini (${meta.model}), saved ${ago(meta.generated_at)}`
    : "Built from the database by fixed rules";
  return (
    <div className={`flex flex-wrap items-center gap-x-3 gap-y-1 ${className}`}>
      <Badge tone={sample ? "neutral" : "gold"}>{!sample && <Spark />}{meta.label}</Badge>
      <span className="text-xs text-ink-soft">{from}</span>
      {meta.notice && <p role="status" className="basis-full text-sm text-ink-soft">{meta.notice}</p>}
    </div>
  );
}
