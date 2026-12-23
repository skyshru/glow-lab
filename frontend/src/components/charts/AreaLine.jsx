import { useEffect, useRef, useState } from "react";
import useTip from "./useTip.jsx";

const H = 190, PAD = { l: 34, r: 14, t: 12, b: 26 };
const fmtDay = (iso) => new Date(`${iso}T12:00`).toLocaleDateString(undefined, { day: "numeric", month: "short" });

/** One series over time: 2px line, 10% area wash, 8px end dot with a surface ring, hairline grid, a crosshair that
 *  snaps to the nearest day. Keyboard: focus the chart, then Left/Right arrows move the crosshair. */
export default function AreaLine({ points, unit = "responses" }) {
  const { box, show, hide, node } = useTip();
  const [hover, setHover] = useState(null);
  const svg = useRef(null);
  const [W, setW] = useState(600); // drawn at the real pixel width, so text stays a readable 11px+
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(260, Math.round(e.contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, [box]);
  const max = Math.max(5, Math.ceil(Math.max(...points.map((p) => p.count)) / 5) * 5);
  const x = (i) => PAD.l + (i * (W - PAD.l - PAD.r)) / (points.length - 1);
  const y = (v) => PAD.t + (1 - v / max) * (H - PAD.t - PAD.b);
  const line = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(p.count).toFixed(1)}`).join(" ");
  const area = `${line} L${x(points.length - 1)} ${y(0)} L${x(0)} ${y(0)} Z`;
  const total = points.reduce((a, p) => a + p.count, 0);
  const at = (i) => ({ title: fmtDay(points[i].date), rows: [{ label: unit, value: points[i].count }] });

  const move = (e) => {
    const r = svg.current.getBoundingClientRect();
    const i = Math.round((((e.clientX - r.left) / r.width) * W - PAD.l) / ((W - PAD.l - PAD.r) / (points.length - 1)));
    const k = Math.max(0, Math.min(points.length - 1, i));
    setHover(k);
    show(e, at(k));
  };
  const key = (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const k = Math.max(0, Math.min(points.length - 1, (hover ?? points.length - 1) + (e.key === "ArrowRight" ? 1 : -1)));
    setHover(k);
    const r = svg.current.getBoundingClientRect();
    const fake = { type: "focus", currentTarget: { getBoundingClientRect: () => ({ left: r.left + (x(k) / W) * r.width, top: r.top + (y(points[k].count) / H) * r.height, width: 0, height: 0 }) } };
    show(fake, at(k));
  };
  const leave = () => { setHover(null); hide(); };

  return (
    <div ref={box} className="relative">
      {node}
      <svg
        ref={svg} viewBox={`0 0 ${W} ${H}`} width={W} height={H} className="block w-full touch-pan-y" tabIndex={0} role="img"
        aria-label={`${total} ${unit} over the last ${points.length} days. Use the left and right arrow keys to read each day.`}
        onPointerMove={move} onPointerLeave={leave} onBlur={leave} onKeyDown={key}
      >
        {[0, 0.5, 1].map((f) => (
          <g key={f}>
            <line x1={PAD.l} x2={W - PAD.r} y1={y(max * f)} y2={y(max * f)} stroke="var(--chart-grid)" strokeWidth="1" />
            <text x={PAD.l - 8} y={y(max * f) + 4} textAnchor="end" fontSize="11" fill="var(--ink-soft)">{Math.round(max * f)}</text>
          </g>
        ))}
        {[0, Math.floor(points.length / 2), points.length - 1].map((i) => (
          <text key={i} x={x(i)} y={H - 6} textAnchor={i === 0 ? "start" : i === points.length - 1 ? "end" : "middle"} fontSize="11" fill="var(--ink-soft)">{fmtDay(points[i].date)}</text>
        ))}
        <path d={area} fill="var(--chart-1)" opacity="0.1" />
        <path d={line} fill="none" stroke="var(--chart-1)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
        {hover !== null && <line x1={x(hover)} x2={x(hover)} y1={PAD.t} y2={H - PAD.b} stroke="var(--ink-soft)" strokeWidth="1" />}
        {(() => {
          const i = hover ?? points.length - 1;
          return <circle cx={x(i)} cy={y(points[i].count)} r="5" fill="var(--chart-1)" stroke="var(--cream-50)" strokeWidth="2" />;
        })()}
      </svg>
    </div>
  );
}
