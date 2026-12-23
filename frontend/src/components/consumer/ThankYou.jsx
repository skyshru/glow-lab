import { useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { Button, Card, DropletLoader } from "../ui";

/** Friendly finish screen with the gently looping serum droplet. */
export default function ThankYou({ heading = "Thank you!", message, details, primary, secondary }) {
  const h1 = useRef(null);
  useEffect(() => h1.current?.focus(), []); // announce the screen to screen readers
  return (
    <div className="mx-auto flex min-h-[70vh] max-w-md items-center">
      <Card variant="glass" className="glow-pop w-full text-center">
        <DropletLoader size={140} label="" className="mx-auto" />
        <h1 ref={h1} tabIndex={-1} className="mt-2 text-5xl outline-none sm:text-6xl">{heading}</h1>
        <p className="mt-3 text-lg text-ink-soft">{message}</p>
        {details && <p className="mt-2 text-sm text-ink-soft">{details}</p>}
        <div className="mt-8 flex flex-col gap-3">
          {primary && <Button as={Link} to={primary.to} size="lg">{primary.label}</Button>}
          {secondary && <Button as={Link} to={secondary.to} variant="secondary" size="lg">{secondary.label}</Button>}
        </div>
      </Card>
    </div>
  );
}
