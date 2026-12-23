import { cx } from "./cx.js";

const tones = {
  gold: "bg-gold-400 text-ink",
  neutral: "bg-peach-200 text-ink border border-control",
  success: "bg-cream-50 text-success border border-success",
  danger: "bg-cream-50 text-danger border border-danger",
};

/** Small status pill. Always includes text, never colour alone. */
export default function Badge({ tone = "neutral", className, children }) {
  return (
    <span className={cx("inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-semibold", tones[tone], className)}>
      {children}
    </span>
  );
}
