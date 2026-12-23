import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import QuestionInput, { isAnswered } from "../../components/consumer/QuestionInput.jsx";
import ThankYou from "../../components/consumer/ThankYou.jsx";
import { Button, Card, ErrorState, LoadingState, ProgressBar } from "../../components/ui";
import { api } from "../../lib/api.js";

/** One question per screen. Each answer is saved as you continue, so you can leave and resume. */
export default function TestFlow() {
  const { participationId } = useParams();
  const [data, setData] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [step, setStep] = useState("intro"); // "intro" | question index | "done"
  const [answers, setAnswers] = useState({}); // question id -> answer being edited
  const [saved, setSaved] = useState({}); // question id -> JSON of what the server has
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [completion, setCompletion] = useState(null);
  const heading = useRef(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let live = true;
    api.get(`/consumer/participations/${participationId}`)
      .then((d) => {
        if (!live) return;
        setData(d);
        setAnswers(d.answers);
        setSaved(Object.fromEntries(Object.entries(d.answers).map(([k, v]) => [k, JSON.stringify(v)])));
      })
      .catch((e) => live && e.status !== 401 && setLoadError(e.message));
    return () => { live = false; };
  }, [participationId, attempt]);

  // Move focus to the heading whenever the screen changes (and once the data has loaded), so screen readers announce it
  useEffect(() => { heading.current?.focus(); window.scrollTo({ top: 0 }); }, [step, Boolean(data)]);

  if (loadError) return (
    <ErrorState title="We couldn't open this test" message={loadError} onRetry={() => { setLoadError(null); setAttempt((n) => n + 1); }}
      action={<Button as={Link} to="/consumer" variant="secondary">Back to my studies</Button>} />
  );
  if (!data) return <LoadingState size={80} label="Loading your test" />;

  const { study, questions } = data;
  const productName = study.product?.name ?? "this study";
  const total = questions.length;

  if (step === "done" || (data.status === "completed" && step === "intro")) {
    const already = step !== "done";
    return (
      <ThankYou
        message={already ? `You've already completed this study. Thank you!` : `Your answers about ${completion?.product_name ?? productName} are on their way to our scientists.`}
        details={already ? undefined : `You answered ${completion?.answered ?? 0} of ${total} questions.`}
        primary={{ to: "/consumer", label: "Back to my studies" }}
        secondary={{ to: "/consumer/diary", label: "Log today's skin diary" }}
      />
    );
  }

  if (step === "intro") {
    const idx = questions.findIndex((q) => !answers[q.id]);
    const firstOpen = idx === -1 ? total - 1 : idx;
    const resuming = Object.keys(answers).length > 0 && firstOpen > 0;
    return (
      <div className="mx-auto max-w-xl">
        <Card variant="glass" className="glow-pop">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Product test</p>
          <h1 ref={heading} tabIndex={-1} className="mt-2 text-4xl outline-none sm:text-5xl">{study.title}</h1>
          <p className="mt-3 text-lg text-ink-soft">{data.intro}</p>
          <ul className="mt-5 space-y-1 text-ink-soft">
            <li>About {study.est_minutes} minutes, {total} short questions</li>
            <li>One question at a time. There are no wrong answers.</li>
            <li>Your answers save as you go, so you can stop and come back.</li>
          </ul>
          <div className="mt-8 flex flex-col gap-3">
            <Button size="lg" onClick={() => setStep(resuming ? firstOpen : 0)}>{resuming ? "Continue where I left off" : "Start"}</Button>
            <Button as={Link} to="/consumer" variant="ghost">Not now</Button>
          </div>
        </Card>
      </div>
    );
  }

  const q = questions[step];
  const answer = answers[q.id];
  const answered = isAnswered(q, answer);
  const isLast = step === total - 1;
  const canSkip = !q.required && !answered;

  const next = async () => {
    setError(null);
    setBusy(true);
    try {
      if (answered && JSON.stringify(answer) !== saved[q.id]) {
        const body = { number: answer.number ?? null, text: answer.text ?? null, choices: answer.choices ?? null, via_voice: Boolean(answer.via_voice) };
        await api.put(`/consumer/participations/${participationId}/answers/${q.id}`, body);
        setSaved((s) => ({ ...s, [q.id]: JSON.stringify(answer) }));
      }
      if (isLast) {
        setCompletion(await api.post(`/consumer/participations/${participationId}/complete`));
        setStep("done");
      } else {
        setStep(step + 1);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl pb-32">
      <ProgressBar label={study.product ? `${productName} test` : study.title} value={step} max={total} valueLabel={`Question ${step + 1} of ${total}`} />
      <Card variant="glass" key={q.id} className="glow-pop mt-6 sm:mt-8">
        {q.arm && <p className="mb-2 inline-block rounded-full bg-gold-400 px-3 py-1 text-xs font-semibold text-ink">{q.arm}</p>}
        <h1 ref={heading} tabIndex={-1} className="text-3xl leading-tight outline-none sm:text-4xl">{q.prompt}</h1>
        {q.help_text && <p className="mt-2 text-ink-soft">{q.help_text}</p>}
        {!q.required && <p className="mt-1 text-sm font-medium text-ink-soft">Optional</p>}
        <div className="mt-8">
          <QuestionInput question={q} answer={answer} onChange={(patch) => setAnswers((a) => ({ ...a, [q.id]: { ...a[q.id], ...patch } }))} />
        </div>
        {error && <p role="alert" className="mt-5 rounded-md bg-cream-50 p-3 text-danger">{error}</p>}
      </Card>

      <div className="fixed inset-x-0 bottom-0 z-40 border-t border-control/30 bg-peach-200/90 backdrop-blur">
        <div className="mx-auto flex max-w-xl gap-3 px-5 pb-[max(1rem,env(safe-area-inset-bottom))] pt-4">
          <Button variant="secondary" size="lg" disabled={busy} onClick={() => setStep(step === 0 ? "intro" : step - 1)} aria-label="Back to the previous question">Back</Button>
          <Button size="lg" className="flex-1" disabled={(!answered && !canSkip) || busy} loading={busy} onClick={next}>
            {isLast ? (canSkip ? "Skip and finish" : "Finish") : canSkip ? "Skip" : "Continue"}
          </Button>
        </div>
      </div>
    </div>
  );
}
