import { forwardRef } from "react";
import { cx } from "./cx.js";
import DropletLoader from "./DropletLoader.jsx";

const variants = {
  primary: "bg-ink text-cream-50 hover:bg-[#523322] shadow-soft",
  gold: "bg-gold-400 text-ink hover:bg-gold-300 shadow-soft",
  secondary: "bg-cream-50 text-ink border border-control hover:bg-cream-100",
  ghost: "bg-transparent text-ink hover:bg-peach-200",
};
const sizes = {
  sm: "min-h-[40px] px-4 text-sm",
  md: "min-h-[48px] px-6 text-base",
  lg: "min-h-[56px] px-8 text-lg",
};

/** variant: primary | gold | secondary | ghost   size: sm | md | lg   as: "button" (default) or a component such as a router <Link> */
const Button = forwardRef(function Button(
  { as: Tag = "button", variant = "primary", size = "md", loading = false, disabled = false, className, children, type, ...rest },
  ref
) {
  const isButton = Tag === "button";
  return (
    <Tag
      ref={ref}
      {...(isButton ? { type: type ?? "button", disabled: disabled || loading } : {})}
      aria-busy={loading || undefined}
      className={cx(
        "inline-flex items-center justify-center gap-2 rounded-full font-medium transition",
        "active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-60",
        variants[variant],
        sizes[size],
        className
      )}
      {...rest}
    >
      {loading && <DropletLoader size={22} label="" className="[&>span]:hidden" />}
      {children}
    </Tag>
  );
});

export default Button;
