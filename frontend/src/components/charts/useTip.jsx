import { useCallback, useRef, useState } from "react";

/** Hover / keyboard-focus tooltip shared by every chart. Tooltips enhance; every value is also in the table view.
 *  show(event, { title, rows: [{ label, value }] }) works for pointer events and focus events alike. */
export default function useTip() {
  const box = useRef(null);
  const [tip, setTip] = useState(null);

  const show = useCallback((e, content) => {
    const host = box.current?.getBoundingClientRect();
    if (!host) return;
    const t = e.currentTarget.getBoundingClientRect();
    const fromPointer = e.type.startsWith("pointer") || e.type.startsWith("mouse");
    const x = fromPointer ? e.clientX - host.left : t.left + t.width / 2 - host.left;
    const y = fromPointer ? e.clientY - host.top : t.top - host.top;
    setTip({ x: Math.max(70, Math.min(x, host.width - 70)), y, ...content });
  }, []);
  const hide = useCallback(() => setTip(null), []);

  const node = tip && (
    <div
      role="tooltip"
      className="pointer-events-none absolute z-20 w-max max-w-[220px] rounded-md bg-ink px-3 py-2 text-sm text-cream-50 shadow-lift"
      style={{ left: tip.x, top: tip.y, transform: "translate(-50%, calc(-100% - 10px))" }}
    >
      {tip.title && <p className="text-xs text-cream-100/80">{tip.title}</p>}
      {tip.rows.map((r) => (
        <p key={r.label} className="flex items-baseline gap-2">
          <strong className="text-base font-semibold">{r.value}</strong>
          <span className="text-cream-100/80">{r.label}</span>
        </p>
      ))}
    </div>
  );
  return { box, show, hide, node };
}
