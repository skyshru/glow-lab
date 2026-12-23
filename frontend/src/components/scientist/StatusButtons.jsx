import { useEffect, useId, useRef, useState } from "react";
import { Button, InlineError, TextArea } from "../ui";
import { api } from "../../lib/api.js";
import { ROLES, useRole } from "../../lib/roles.js";

const OPTIONS = [
  { id: "tested", label: "Tested" },
  { id: "adopted", label: "Adopted" },
  { id: "rejected", label: "Rejected" },
];
const when = (iso) => new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
const byName = (id) => ROLES.find((r) => r.id === id)?.label;

/** Mark one insight Tested, Adopted or Rejected. Saved to the database. Press the chosen one again to clear it.
 *  `insight` has { key, status, note, history, updated_at }; `onSaved` gets the server's answer. */
export default function StatusButtons({ insight, onSaved }) {
  const role = useRole();
  const gid = useId();
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(null);
  const [flash, setFlash] = useState("");
  const [noteOpen, setNoteOpen] = useState(false);
  const [draft, setDraft] = useState(insight.note ?? "");
  const noteBtn = useRef(null);
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);

  const save = async (status, note, label) => {
    setBusy(status); setError(null);
    try {
      const res = await api.post("/scientist/insights/status", { key: insight.key, status, note: note || null, by: role?.id ?? "scientist" });
      onSaved(res);
      setFlash(label);
      clearTimeout(timer.current);
      timer.current = setTimeout(() => setFlash(""), 3500);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(null);
    }
  };

  const choose = (id) => {
    const clear = insight.status === id;
    save(clear ? "new" : id, insight.note, clear ? "Decision cleared." : `Saved as ${OPTIONS.find((o) => o.id === id).label}.`);
  };
  const saveNote = async (e) => {
    e.preventDefault();
    await save(insight.status, draft.trim(), draft.trim() ? "Note saved." : "Note removed.");
    setNoteOpen(false);
    noteBtn.current?.focus();
  };

  const decided = insight.status !== "new";
  return (
    <div className="space-y-3">
      <div role="group" aria-labelledby={`${gid}-l`} className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <span id={`${gid}-l`} className="text-sm font-semibold uppercase tracking-wide text-ink-soft">Your decision</span>
        <div className="flex flex-wrap gap-2">
          {OPTIONS.map((o) => {
            const on = insight.status === o.id;
            return (
              <Button key={o.id} size="sm" variant={on ? "primary" : "secondary"} aria-pressed={on} loading={busy === o.id} disabled={busy !== null && busy !== o.id}
                onClick={() => choose(o.id)}>
                {on && <span aria-hidden="true">✓</span>}{o.label}
              </Button>
            );
          })}
        </div>
        <span role="status" aria-live="polite" className="text-sm text-success">{flash}</span>
      </div>

      <p className="text-sm text-ink-soft">
        Status: <strong className="font-semibold text-ink">{insight.status_label}</strong>
        {decided && insight.updated_at && <> · {when(insight.updated_at)}{byName(insight.decided_by) ? ` · ${byName(insight.decided_by)}` : ""}</>}
        {!decided && " · press a button to record what the team decided"}
      </p>

      {decided && insight.note && !noteOpen && <p className="rounded-md bg-peach-100 p-3 text-sm"><strong className="font-semibold">Note:</strong> {insight.note}</p>}

      {noteOpen ? (
        <form onSubmit={saveNote} className="space-y-2">
          <TextArea label="Note for the team (optional)" value={draft} onChange={setDraft} maxLength={500} rows={3}
            placeholder="Why was it tested, adopted or rejected? What did the bench show?" />
          <div className="flex gap-2">
            <Button type="submit" size="sm" loading={busy === insight.status}>Save note</Button>
            <Button size="sm" variant="ghost" onClick={() => { setNoteOpen(false); setDraft(insight.note ?? ""); noteBtn.current?.focus(); }}>Cancel</Button>
          </div>
        </form>
      ) : (
        <button ref={noteBtn} type="button" disabled={!decided} onClick={() => { setDraft(insight.note ?? ""); setNoteOpen(true); }}
          className="min-h-[44px] rounded-full px-1 text-sm font-medium text-ink underline underline-offset-4 disabled:cursor-not-allowed disabled:text-ink-soft disabled:no-underline">
          {insight.note ? "Edit note" : "Add a note"}{!decided && " (choose a status first)"}
        </button>
      )}

      {insight.history?.length > 1 && (
        <details className="text-sm">
          <summary className="min-h-[44px] cursor-pointer py-2 font-medium">History ({insight.history.length})</summary>
          <ol className="space-y-1 pl-1 text-ink-soft">
            {[...insight.history].reverse().map((h, i) => (
              <li key={h.at + i}>{when(h.at)} · <strong className="font-semibold text-ink">{h.status === "new" ? "Cleared" : h.status[0].toUpperCase() + h.status.slice(1)}</strong>
                {byName(h.by) ? ` · ${byName(h.by)}` : ""}{h.note ? ` · “${h.note}”` : ""}</li>
            ))}
          </ol>
        </details>
      )}
      <InlineError>{error}</InlineError>
    </div>
  );
}
