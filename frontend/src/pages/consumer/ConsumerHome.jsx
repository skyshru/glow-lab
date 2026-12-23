import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useConsumer } from "../../components/consumer/ConsumerSession.jsx";
import { Badge, Button, Card, ErrorState, LoadingState, ProgressBar } from "../../components/ui";
import { api, localDate } from "../../lib/api.js";

const FACE = { 1: "😞", 2: "🙁", 3: "😐", 4: "🙂", 5: "😍" };

export default function ConsumerHome() {
  const { signOut } = useConsumer();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  const load = () => {
    setError(null);
    api.get(`/consumer/home?today=${localDate()}`).then(setData).catch((e) => e.status !== 401 && setError(e.message));
  };
  useEffect(load, []);

  if (error) return <ErrorState title="We couldn't load your studies" message={error} onRetry={load} />;
  if (!data) return <LoadingState size={80} label="Loading your studies" />;

  const { consumer, studies, diary } = data;
  const open = studies.filter((s) => s.status !== "completed").length;

  return (
    <div className="mx-auto max-w-3xl space-y-10 pb-10">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Consumer</p>
        <h1 className="mt-2 text-5xl sm:text-6xl">Welcome back</h1>
        <p className="mt-3 max-w-xl text-lg text-ink-soft">
          Your honest opinions help our scientists make better skincare.
          {open > 0 ? ` You have ${open} ${open === 1 ? "study" : "studies"} waiting.` : " You're all caught up. Thank you!"}
        </p>
        <p className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-ink-soft">
          <span>Demo consumer <strong className="text-ink">{consumer.code}</strong> · {consumer.label}</span>
          <button type="button" onClick={signOut} className="min-h-[44px] rounded-full px-3 font-medium text-ink underline underline-offset-4">Switch</button>
        </p>
      </header>

      <section aria-labelledby="studies-h" className="space-y-4">
        <h2 id="studies-h" className="text-3xl">Your studies</h2>
        {studies.length === 0 && <Card variant="flat">No studies right now. Check back soon.</Card>}
        <ul className="grid gap-4 sm:grid-cols-2">
          {studies.map((s) => <li key={s.participation_id}><StudyCard s={s} /></li>)}
        </ul>
      </section>

      <section aria-labelledby="diary-h">
        <Card variant="peach">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-text">Every day · 1 minute</p>
              <h2 id="diary-h" className="mt-1 text-3xl">Daily skin diary</h2>
            </div>
            {diary.streak > 0 && <Badge tone="gold">{diary.streak}-day streak</Badge>}
          </div>
          <p className="mt-3 text-ink-soft">
            {diary.today
              ? <>Today's entry is saved: mood {FACE[diary.today.mood]}, skin {FACE[diary.today.skin_rating]}. Nice work!</>
              : "How are you and your skin today? A quick check-in builds a picture over time."}
          </p>
          <Button as={Link} to="/consumer/diary" className="mt-5" variant={diary.today ? "secondary" : "primary"}>
            {diary.today ? "Update today's entry" : "Log today"}
          </Button>
        </Card>
      </section>
    </div>
  );
}

function StudyCard({ s }) {
  const done = s.status === "completed";
  const started = s.status === "in_progress";
  return (
    <Card variant={done ? "flat" : "solid"} className="flex h-full flex-col">
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-text">{s.product?.name ?? "Product test"}</p>
        {done ? <Badge tone="success">✓ Completed</Badge> : started ? <Badge>In progress</Badge> : <Badge tone="gold">New</Badge>}
      </div>
      <h3 className="mt-2 text-2xl">{s.title}</h3>
      <p className="mt-2 flex-1 text-ink-soft">{s.description}</p>
      <p className="mt-3 text-sm text-ink-soft">About {s.est_minutes} minutes · {s.questions_total} questions</p>
      {started && <ProgressBar className="mt-4" label="Your progress" value={s.questions_answered} max={s.questions_total}
        valueLabel={`${s.questions_answered} of ${s.questions_total} answered`} />}
      <Button as={Link} to={`/consumer/test/${s.participation_id}`} className="mt-5" variant={done ? "secondary" : "primary"}>
        {done ? "View" : started ? "Continue" : "Start"}
      </Button>
    </Card>
  );
}
