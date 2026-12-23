import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, ErrorState, InlineError, LoadingState, Modal } from "../../components/ui";
import { api } from "../../lib/api.js";

const KIND = { survey: "Survey", ab_concept: "A/B concept test", blind_test: "Blind product test" };
const STATUS = { draft: ["Draft", "neutral"], live: ["Live", "gold"], closed: ["Closed", "neutral"] };

export default function StudiesList() {
  const [studies, setStudies] = useState(null);
  const [error, setError] = useState(null);
  const [confirm, setConfirm] = useState(null); // { study, action: "close" | "delete" }
  const [busy, setBusy] = useState(false);

  const load = () => api.get("/insights/studies").then(setStudies).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const run = async () => {
    setBusy(true);
    try {
      if (confirm.action === "close") await api.post(`/insights/studies/${confirm.study.id}/close`);
      else await api.del(`/insights/studies/${confirm.study.id}`);
      setConfirm(null);
      await load();
    } catch (e) { setError(e.message); setConfirm(null); } finally { setBusy(false); }
  };

  if (!studies) return error
    ? <ErrorState title="We couldn't load the studies" message={error} onRetry={() => { setError(null); load(); }} />
    : <LoadingState size={80} label="Loading studies" />;

  return (
    <div className="space-y-6 pb-12">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Insights Specialist</p>
          <h1 className="mt-1 text-5xl sm:text-6xl">Studies</h1>
        </div>
        <Button as={Link} to="/insights/studies/new">New study</Button>
      </header>
      <InlineError>{error}</InlineError>
      <ul className="space-y-3">
        {studies.map((s) => {
          const [statusLabel, tone] = STATUS[s.status] ?? STATUS.draft;
          return (
            <li key={s.id}>
              <Card variant="solid" className="!p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={tone}>{statusLabel}</Badge><Badge>{KIND[s.kind] ?? s.kind}</Badge>
                    </div>
                    <h2 className="mt-2 text-2xl leading-snug">{s.title}</h2>
                    <p className="mt-1 text-sm text-ink-soft">
                      {s.questions} questions · {s.invited} invited · {s.started} started · <strong className="text-ink">{s.completed} finished</strong>
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {s.status !== "draft" && <Button as={Link} size="sm" to={`/insights?study=${s.id}`}>View results</Button>}
                    {s.status === "draft" && <Button as={Link} size="sm" to={`/insights/studies/${s.id}/edit`}>Edit</Button>}
                    {s.status === "live" && <Button size="sm" variant="secondary" onClick={() => setConfirm({ study: s, action: "close" })}>Close</Button>}
                    {s.status === "draft" && <Button size="sm" variant="ghost" onClick={() => setConfirm({ study: s, action: "delete" })}>Delete</Button>}
                  </div>
                </div>
              </Card>
            </li>
          );
        })}
      </ul>

      <Modal
        open={Boolean(confirm)} onClose={() => setConfirm(null)}
        title={confirm?.action === "close" ? "Close this study?" : "Delete this draft?"}
        footer={<>
          <Button variant="ghost" onClick={() => setConfirm(null)}>Cancel</Button>
          <Button loading={busy} onClick={run}>{confirm?.action === "close" ? "Close study" : "Delete draft"}</Button>
        </>}
      >
        {confirm?.action === "close"
          ? "Consumers will no longer see it or be able to answer. Everything collected so far stays in the dashboard and exports."
          : "The draft and its questions will be removed. This can't be undone."}
        <span className="mt-2 block font-medium text-ink">{confirm?.study.title}</span>
      </Modal>
    </div>
  );
}
