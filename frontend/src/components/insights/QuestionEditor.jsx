import { CSS } from "@dnd-kit/utilities";
import { useSortable } from "@dnd-kit/sortable";
import { useState } from "react";
import { Badge, Button, Checkbox, TextInput } from "../ui";

const KIND_LABEL = { emoji: "Face rating", slider: "Slider", single: "Single choice", multi: "Multiple choice", text: "Open text" };
const ROLE_LABEL = { overall: "Headline rating", intent: "Purchase intent" };

/** One question in the builder: drag handle, prompt, and a details panel. Reordering works three ways:
 *  drag the handle with a mouse or finger, focus the handle and use Space + arrow keys, or use the Move buttons. */
export default function QuestionEditor({ q, index, total, onChange, onMove, onRemove }) {
  const { attributes, listeners, setNodeRef, setActivatorNodeRef, transform, transition, isDragging } = useSortable({ id: q.uid });
  const [open, setOpen] = useState(false);
  const set = (patch) => onChange({ ...q, ...patch });
  const setConfig = (patch) => onChange({ ...q, config: { ...q.config, ...patch } });
  const title = q.prompt.trim() || "(untitled question)";

  return (
    <li
      ref={setNodeRef}
      style={{ transform: CSS.Transform.toString(transform), transition }}
      className={`rounded-lg bg-cream-50 p-4 shadow-soft sm:p-5 ${isDragging ? "relative z-10 ring-2 ring-ink" : ""}`}
    >
      <div className="flex items-start gap-3">
        <button
          type="button" ref={setActivatorNodeRef} {...attributes} {...listeners}
          aria-label={`Reorder question ${index + 1}: ${title}. Press space to pick up, then the arrow keys to move it.`}
          className="mt-1 flex h-11 w-11 shrink-0 cursor-grab touch-none items-center justify-center rounded-md border border-control text-xl hover:bg-cream-100 active:cursor-grabbing"
        >
          <span aria-hidden="true">⠿</span>
        </button>
        <div className="min-w-0 flex-1">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <Badge>{index + 1}</Badge>
            <Badge>{KIND_LABEL[q.kind]}</Badge>
            {q.arm && <Badge tone="gold">{q.arm}</Badge>}
            {q.config.role && <Badge tone="success">{ROLE_LABEL[q.config.role]}</Badge>}
            {q.formula_property && <Badge>Informs: {q.formula_property.replace(/_/g, " ")}</Badge>}
            {!q.required && <span className="text-sm text-ink-soft">Optional</span>}
          </div>
          <TextInput label={`Question ${index + 1} text`} hideLabel value={q.prompt} maxLength={240} placeholder="Write the question…" onChange={(prompt) => set({ prompt })} />
          <div className="mt-3 flex flex-wrap gap-2">
            <Button size="sm" variant="secondary" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Hide details" : "Edit details"}</Button>
            <Button size="sm" variant="ghost" disabled={index === 0} onClick={() => onMove(-1)} aria-label={`Move up, question ${index + 1}`}>Move up</Button>
            <Button size="sm" variant="ghost" disabled={index === total - 1} onClick={() => onMove(1)} aria-label={`Move down, question ${index + 1}`}>Move down</Button>
            <Button size="sm" variant="ghost" onClick={onRemove} aria-label={`Remove, question ${index + 1}`}>Remove</Button>
          </div>
          {open && (
            <div className="mt-4 space-y-4 rounded-md bg-peach-100 p-4">
              <TextInput label="Helper text (optional)" hint="Shown under the question." value={q.help_text ?? ""} maxLength={240} onChange={(help_text) => set({ help_text })} />
              <Checkbox checked={q.required} onChange={(required) => set({ required })} label="Required" description="People must answer before they can continue." />
              {q.kind === "slider" && (
                <div className="grid gap-4 sm:grid-cols-2">
                  <TextInput label="Left end (0)" value={q.config.min_label ?? ""} maxLength={40} onChange={(min_label) => setConfig({ min_label })} />
                  <TextInput label="Right end (10)" value={q.config.max_label ?? ""} maxLength={40} onChange={(max_label) => setConfig({ max_label })} />
                </div>
              )}
              {q.kind === "emoji" && (
                <fieldset>
                  <legend className="mb-2 font-medium">Face labels</legend>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {q.config.options.map((o, i) => (
                      <TextInput key={i} label={`${o.emoji} face ${i + 1}`} value={o.label} maxLength={40}
                        onChange={(label) => setConfig({ options: q.config.options.map((x, j) => (j === i ? { ...x, label } : x)) })} />
                    ))}
                  </div>
                </fieldset>
              )}
              {(q.kind === "single" || q.kind === "multi") && <OptionsEditor q={q} setConfig={setConfig} />}
            </div>
          )}
        </div>
      </div>
    </li>
  );
}

/** One option per line. We keep the raw text locally so pressing Enter works as people expect. */
function OptionsEditor({ q, setConfig }) {
  const [text, setText] = useState(q.config.options.map((o) => o.label).join("\n"));
  const parse = (value) => {
    setText(value);
    const options = value.split("\n").map((l) => l.trim()).filter(Boolean).map((label) => q.config.options.find((o) => o.label === label) ?? { label });
    setConfig({ options, ...(q.kind === "multi" ? { max_select: Math.max(1, Math.min(q.config.max_select ?? 4, options.length || 1)) } : {}) });
  };
  return (
    <div className="space-y-3">
      <div>
        <label htmlFor={`opt-${q.uid}`} className="mb-1.5 block font-medium">Options</label>
        <p className="mb-1.5 text-sm text-ink-soft">One per line. {q.kind === "single" ? "2 to 8 options." : "2 to 16 options."}</p>
        <textarea id={`opt-${q.uid}`} rows={Math.max(3, (q.config.options?.length ?? 0) + 1)} value={text} onChange={(e) => parse(e.target.value)}
          className="block w-full rounded-md border border-control bg-cream-50 p-3 text-base" />
      </div>
      {q.kind === "multi" && (
        <TextInput label="Most options a person can pick" type="number" min={1} max={q.config.options.length} value={String(q.config.max_select ?? 4)} maxLength={2}
          onChange={(v) => setConfig({ max_select: Math.max(1, Math.min(Number(v) || 1, q.config.options.length)) })} />
      )}
    </div>
  );
}
