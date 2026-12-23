import { useId } from "react";
import { cx } from "./cx.js";

/** Subtle animated serum-droplet loader. Announces itself to screen readers; stills under reduced motion. */
export default function DropletLoader({ size = 64, label = "Loading", ellipsis = true, className }) {
  const id = useId();
  return (
    <span role="status" className={cx("inline-flex flex-col items-center gap-2", className)}>
      <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" focusable="false">
        <defs>
          <radialGradient id={`${id}-glass`} cx="35%" cy="30%" r="80%">
            <stop offset="0" stopColor="#fff" stopOpacity="0.95" />
            <stop offset="0.25" stopColor="var(--gold-300)" />
            <stop offset="1" stopColor="var(--gold-400)" />
          </radialGradient>
        </defs>
        {/* ripples on the "surface" */}
        <ellipse className="glow-ripple" cx="32" cy="52" rx="22" ry="5" fill="none" stroke="var(--control)" strokeWidth="1.5" />
        <ellipse className="glow-ripple glow-ripple2" cx="32" cy="52" rx="14" ry="3" fill="none" stroke="var(--control)" strokeWidth="1.5" />
        {/* falling droplet */}
        <g className="glow-drop">
          <path d="M32 8 C32 8 20 24 20 33 a12 12 0 0 0 24 0 C44 24 32 8 32 8 Z" fill={`url(#${id}-glass)`} stroke="var(--ink)" strokeOpacity="0.55" strokeWidth="1.5" />
          <ellipse cx="27" cy="30" rx="2.6" ry="4.5" fill="#fff" opacity="0.85" transform="rotate(18 27 30)" />
        </g>
        {/* gold flecks */}
        <rect className="glow-fleck" x="12" y="18" width="3.5" height="3.5" rx="0.8" fill="var(--gold-400)" transform="rotate(25 14 20)" />
        <rect className="glow-fleck" style={{ animationDelay: "0.6s" }} x="48" y="26" width="3" height="3" rx="0.7" fill="var(--gold-400)" transform="rotate(-15 50 28)" />
        <rect className="glow-fleck" style={{ animationDelay: "1.2s" }} x="50" y="10" width="2.5" height="2.5" rx="0.6" fill="var(--gold-300)" />
      </svg>
      {label && <span className={cx("text-ink-soft", size >= 100 ? "text-base" : "text-sm")}>{label}{ellipsis ? "…" : ""}</span>}
    </span>
  );
}
