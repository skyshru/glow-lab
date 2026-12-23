import { cx } from "./cx.js";

const variants = {
  solid: "bg-cream-50 shadow-soft",
  glass: "bg-cream-50/70 backdrop-blur-md border border-white/60 shadow-soft",
  peach: "bg-peach-200 shadow-soft",
  flat: "bg-cream-50 border border-peach-500",
};

/** variant: solid | glass | peach | flat. Optional eyebrow (small gold label) and title.
 *  headingLevel: which heading tag the title uses (keep headings in order: h2 under a page h1, h3 under an h2). */
export default function Card({ as: Tag = "section", variant = "solid", eyebrow, title, headingLevel = 3, className, children, ...rest }) {
  const Heading = `h${headingLevel}`;
  return (
    <Tag className={cx("rounded-lg p-6 sm:p-8", variants[variant], className)} {...rest}>
      {eyebrow && <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-text">{eyebrow}</p>}
      {title && <Heading className={cx("text-2xl sm:text-3xl", eyebrow && "mt-1")}>{title}</Heading>}
      {(eyebrow || title) && children ? <div className="mt-4">{children}</div> : children}
    </Tag>
  );
}
