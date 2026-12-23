/** Decorative background: creamy swatches, glassy serum droplets, gold flecks. Hidden from assistive tech. */
export default function Backdrop() {
  const fleck = (x, y, s, r, c = "var(--gold-400)") => (
    <rect key={`${x}${y}`} x={x} y={y} width={s} height={s} rx={s * 0.22} fill={c} transform={`rotate(${r} ${x + s / 2} ${y + s / 2})`} />
  );
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      className="pointer-events-none fixed inset-0 -z-10 h-full w-full"
      viewBox="0 0 1000 700"
      preserveAspectRatio="xMidYMid slice"
    >
      <defs>
        <linearGradient id="bd-cream" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity="0.95" />
          <stop offset="1" stopColor="var(--cream-200)" stopOpacity="0.9" />
        </linearGradient>
        <radialGradient id="bd-glass" cx="35%" cy="30%" r="75%">
          <stop offset="0" stopColor="#fff" stopOpacity="0.7" />
          <stop offset="0.5" stopColor="var(--peach-600)" stopOpacity="0.25" />
          <stop offset="1" stopColor="var(--caramel)" stopOpacity="0.28" />
        </radialGradient>
      </defs>
      {/* cream swatches */}
      <path d="M760 70c60-40 170-30 200 30s-30 120-110 140-150 10-170-40 20-100 80-130z" fill="url(#bd-cream)" opacity="0.8" />
      <path d="M-30 520c80-60 210-50 290-10s90 100 20 140-230 40-300-10-50-90-10-120z" fill="url(#bd-cream)" opacity="0.75" />
      <circle cx="170" cy="190" r="48" fill="url(#bd-cream)" opacity="0.85" />
      {/* glass droplets */}
      <g stroke="#fff" strokeOpacity="0.55" strokeWidth="1.5" fill="url(#bd-glass)">
        <circle cx="560" cy="90" r="34" />
        <circle cx="610" cy="128" r="14" />
        <circle cx="880" cy="470" r="42" />
        <circle cx="830" cy="520" r="16" />
        <circle cx="350" cy="610" r="26" />
        <circle cx="75" cy="360" r="18" />
      </g>
      {/* gold flecks */}
      {fleck(540, 70, 7, 20)}{fleck(600, 150, 5, -25, "var(--gold-300)")}{fleck(870, 440, 8, 35)}
      {fleck(905, 500, 5, 10, "var(--gold-300)")}{fleck(335, 595, 6, -10)}{fleck(70, 340, 5, 40)}
      {fleck(740, 300, 4, 15)}{fleck(240, 80, 5, -30, "var(--gold-300)")}{fleck(450, 520, 4, 25)}
    </svg>
  );
}
