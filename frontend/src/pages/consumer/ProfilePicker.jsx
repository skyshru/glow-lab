import { useEffect, useState } from "react";
import { Button, Card, ErrorState, LoadingState } from "../../components/ui";
import { api, storeConsumerCode } from "../../lib/api.js";

/** Prototype sign-in: choose one of a few FICTIONAL consumers. */
export default function ProfilePicker() {
  const [profiles, setProfiles] = useState(null);
  const [error, setError] = useState(null);

  const load = () => {
    setError(null);
    api.get("/consumer/demo-profiles").then(setProfiles).catch((e) => setError(e.message));
  };
  useEffect(load, []);

  const choose = (code) => {
    storeConsumerCode(code);
    window.location.assign("/consumer"); // reload so the session picks the new consumer up everywhere
  };

  return (
    <div className="mx-auto max-w-2xl space-y-8">
      <header className="text-center">
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Consumer</p>
        <h1 className="mt-2 text-5xl">Welcome to Glow Lab</h1>
        <p className="mt-3 text-lg text-ink-soft">Choose who you'd like to be for this demo. These are fictional consumers, so there's nothing to sign up for.</p>
      </header>
      {error && <ErrorState title="We couldn't load the demo profiles" message={error} onRetry={load} />}
      {!profiles && !error && <LoadingState label="Loading the demo profiles" className="min-h-[20vh]" />}
      <ul className="grid gap-4 sm:grid-cols-2">
        {profiles?.map((p) => (
          <li key={p.code}>
            <Card variant="solid" className="flex h-full flex-col">
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-text">{p.code}</p>
              <h2 className="mt-1 text-2xl">{p.title}</h2>
              <p className="mt-2 flex-1 text-ink-soft">{p.label}</p>
              <Button className="mt-5" onClick={() => choose(p.code)}>Continue as {p.code}</Button>
            </Card>
          </li>
        ))}
      </ul>
    </div>
  );
}
