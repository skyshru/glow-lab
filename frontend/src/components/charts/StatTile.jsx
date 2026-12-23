import { cx } from "../ui/cx.js";

/** A single headline number. `hero` is the one big figure a dashboard leads with (>= 48px, same sans as the rest,
 *  proportional figures). Exactly one hero per view. */
export default function StatTile({ label, value, note, hero = false, className }) {
  return (
    <div className={cx("rounded-lg bg-cream-50 p-5 shadow-soft", className)}>
      <p className="text-sm text-ink-soft">{label}</p>
      <p className={cx("mt-1 font-body font-semibold leading-none text-ink", hero ? "text-6xl sm:text-7xl" : "text-4xl")}>{value}</p>
      {note && <p className="mt-2 text-sm text-ink-soft">{note}</p>}
    </div>
  );
}
