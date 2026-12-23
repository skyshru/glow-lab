import { cx } from "./cx.js";
import Button from "./Button.jsx";
import Card from "./Card.jsx";
import DropletLoader from "./DropletLoader.jsx";

/** Waiting for data. Same loader, same spacing, everywhere. `hint` is for long waits (such as the AI). */
export function LoadingState({ label = "Loading", hint, size = 72, className }) {
  return (
    <div className={cx("flex min-h-[40vh] flex-col items-center justify-center gap-2 text-center", className)} aria-busy="true">
      <DropletLoader size={size} label={label} />
      {hint && <p className="max-w-sm text-sm text-ink-soft">{hint}</p>}
    </div>
  );
}

/** Nothing here yet. Always say what to do next. */
export function EmptyState({ title, children, action, className }) {
  return (
    <Card variant="flat" className={cx("mx-auto max-w-xl text-center", className)}>
      <h2 className="text-2xl">{title}</h2>
      {children && <div className="mt-2 text-ink-soft">{children}</div>}
      {action && <div className="mt-5 flex flex-wrap justify-center gap-3">{action}</div>}
    </Card>
  );
}

/** Something failed. Says it in plain words and offers a way forward. */
export function ErrorState({ title = "That didn't work", message, onRetry, retryLabel = "Try again", action, className }) {
  const text = typeof message === "string" ? message : message?.message;
  return (
    <Card variant="flat" role="alert" className={cx("mx-auto max-w-xl text-center", className)}>
      <h2 className="text-2xl">{title}</h2>
      <p className="mt-2 text-danger">{text || "Something went wrong. Please try again."}</p>
      {(onRetry || action) && (
        <div className="mt-5 flex flex-wrap justify-center gap-3">
          {onRetry && <Button onClick={onRetry}>{retryLabel}</Button>}
          {action}
        </div>
      )}
    </Card>
  );
}

/** A small error that sits inside a form or card. */
export function InlineError({ children, onRetry }) {
  if (!children) return null;
  return (
    <p role="alert" className="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-md bg-cream-50 p-3 text-danger">
      <span>{typeof children === "string" ? children : children.message}</span>
      {onRetry && <button type="button" onClick={onRetry} className="min-h-[44px] rounded-full px-3 font-medium text-ink underline underline-offset-4">Try again</button>}
    </p>
  );
}
