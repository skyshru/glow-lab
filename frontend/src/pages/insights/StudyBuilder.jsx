import {
  closestCenter, DndContext, KeyboardSensor, PointerSensor, TouchSensor, useSensor, useSensors,
} from "@dnd-kit/core";
import { arrayMove, SortableContext, sortableKeyboardCoordinates, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AudienceModal from "../../components/insights/AudienceModal.jsx";
import QuestionEditor from "../../components/insights/QuestionEditor.jsx";
import { Button, Card, DropletLoader, InlineError, Select, TextInput } from "../../components/ui";
import { DEFAULT_FACES } from "../../components/ui/EmojiRating.jsx";
import { api } from "../../lib/api.js";

let counter = 0;
const withUid = (q) => ({ ...q, uid: `q${++counter}-${Math.random().toString(36).slice(2, 7)}` });
const strip = ({ uid, ...q }) => q;

const NEW_QUESTION = {
  emoji: { kind: "emoji", prompt: "", required: true, config: { options: DEFAULT_FACES } },
  slider: { kind: "slider", prompt: "", required: true, config: { min: 0, max: 10, step: 1, min_label: "", max_label: "" } },
  single: { kind: "single", prompt: "", required: true, config: { options: [{ label: "Yes" }, { label: "No" }] } },
  multi: { kind: "multi", prompt: "", required: true, config: { options: [{ label: "Option 1" }, { label: "Option 2" }, { label: "Option 3" }], max_select: 3 } },
  text: { kind: "text", prompt: "", required: false, config: { max_length: 600 } },
};
const ADD_LABEL = { emoji: "Face rating", slider: "Slider", single: "Single choice", multi: "Multiple choice", text: "Open text" };

export default function StudyBuilder() {
  const { id } = useParams();
  const nav = useNavigate();
  const [step, setStep] = useState(id ? "loading" : "template");
  const [templates, setTemplates] = useState([]);
  const [products, setProducts] = useState([]);
  const [tpl, setTpl] = useState(null);
  const [setup, setSetup] = useState({ product_id: "", product_b_id: "", a: { name: "", description: "" }, b: { name: "", description: "" } });
  const [study, setStudy] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [publishOpen, setPublishOpen] = useState(false);
  const [publishError, setPublishError] = useState(null);
  const heading = useRef(null);

  const loadTemplates = () => {
    setError(null);
    api.get("/insights/templates").then(setTemplates).catch((e) => setError(e.message));
  };
  useEffect(() => {
    loadTemplates();
    api.get("/insights/products").then(setProducts).catch(() => {});
  }, []);
  useEffect(() => {
    if (!id) return;
    api.get(`/insights/studies/${id}`).then((s) => {
      setStudy({ ...s, questions: s.questions.map(withUid) });
      setStep("edit");
    }).catch((e) => { setError(e.message); setStep("template"); });
  }, [id]);
  useEffect(() => { heading.current?.focus(); }, [step]);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(TouchSensor, { activationConstraint: { delay: 180, tolerance: 6 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );
  const ids = useMemo(() => study?.questions.map((q) => q.uid) ?? [], [study]);
  const posOf = (uid) => ids.indexOf(uid) + 1;
  const promptOf = (uid) => study.questions.find((q) => q.uid === uid)?.prompt.trim() || "untitled question";
  const reorder = (from, to) => setStudy((s) => ({ ...s, questions: arrayMove(s.questions, from, to) }));
  const announcements = {
    onDragStart: ({ active }) => `Picked up question ${posOf(active.id)}: ${promptOf(active.id)}.`,
    onDragOver: ({ over }) => (over ? `Now over position ${posOf(over.id)} of ${ids.length}.` : undefined),
    onDragEnd: ({ over }) => (over ? `Dropped. The question is now number ${posOf(over.id)} of ${ids.length}.` : "Dropped back where it was."),
    onDragCancel: () => "Cancelled. The question went back where it was.",
  };

  const template = templates.find((t) => t.id === tpl);
  const canCreate = template && (
    (template.needs === "product" && setup.product_id) ||
    (template.needs === "samples" && setup.product_id) ||
    (template.needs === "concepts" && setup.a.name.trim() && setup.b.name.trim())
  );

  const createDraft = async () => {
    setBusy(true); setError(null);
    try {
      const body = template.needs === "concepts"
        ? { concept_a: setup.a, concept_b: setup.b }
        : { product_id: Number(setup.product_id), product_b_id: setup.product_b_id ? Number(setup.product_b_id) : null };
      const d = await api.post(`/insights/templates/${tpl}/draft`, body);
      setStudy({ ...d, status: "draft", questions: d.questions.map(withUid) });
      setStep("edit");
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  };

  const payload = () => ({
    title: study.title, public_title: study.public_title, description: study.description, kind: study.kind,
    settings: study.settings, questions: study.questions.map(strip),
  });
  const save = async () => {
    setBusy(true); setError(null); setNotice(null);
    try {
      let sid = study.id;
      if (sid) await api.put(`/insights/studies/${sid}`, payload());
      else sid = (await api.post("/insights/studies", payload())).id;
      setNotice(`Draft saved at ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}.`);
      if (!study.id) nav(`/insights/studies/${sid}/edit`, { replace: true });
      else setStudy((s) => ({ ...s, id: sid }));
      return sid;
    } catch (e) { setError(e.message); return null; } finally { setBusy(false); }
  };
  const publish = async (audience) => {
    setBusy(true); setPublishError(null);
    try {
      let sid = study.id;
      if (sid) await api.put(`/insights/studies/${sid}`, payload());
      else sid = (await api.post("/insights/studies", payload())).id;
      await api.post(`/insights/studies/${sid}/publish`, audience);
      nav(`/insights?study=${sid}`);
    } catch (e) { setPublishError(e.message); } finally { setBusy(false); }
  };

  if (step === "loading") return <div className="flex min-h-[40vh] items-center justify-center"><DropletLoader size={80} label="Loading the draft" /></div>;

  // ------------------------------------------------------------------ step 1 and 2: choose a template and set it up
  if (step === "template") {
    return (
      <div className="space-y-6 pb-12">
        <header>
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Study builder</p>
          <h1 ref={heading} tabIndex={-1} className="mt-1 text-5xl outline-none sm:text-6xl">New study</h1>
          <p className="mt-2 max-w-2xl text-lg text-ink-soft">Start from a template. You can change every question afterwards.</p>
        </header>
        <fieldset>
          <legend className="sr-only">Choose a template</legend>
          <div className="grid gap-4 md:grid-cols-3">
            {templates.map((t) => {
              const on = tpl === t.id;
              return (
                <label key={t.id} className="relative block cursor-pointer">
                  <input type="radio" name="template" className="peer sr-only" checked={on} onChange={() => setTpl(t.id)} />
                  <span className={`flex h-full flex-col rounded-lg border bg-cream-50 p-5 shadow-soft transition peer-focus-visible:outline peer-focus-visible:outline-[3px] peer-focus-visible:outline-offset-4 peer-focus-visible:outline-ink ${on ? "border-[3px] border-ink" : "border-control hover:bg-cream-100"}`}>
                    <span className="font-display text-2xl font-semibold">{on && "✓ "}{t.name}</span>
                    <span className="mt-2 flex-1 text-ink-soft">{t.summary}</span>
                    <span className="mt-3 text-sm text-ink-soft">About {t.minutes} minutes for consumers</span>
                  </span>
                </label>
              );
            })}
          </div>
        </fieldset>

        {template && (
          <Card variant="solid" title="Set it up" headingLevel={2} className="glow-pop max-w-2xl">
            <div className="space-y-4">
              {template.needs === "product" && (
                <Select label="Which product?" value={setup.product_id} onChange={(v) => setSetup({ ...setup, product_id: v })} placeholder="Choose a product"
                  options={products.map((p) => ({ value: p.id, label: p.name }))} />
              )}
              {template.needs === "samples" && (
                <>
                  <Select label="Sample 1" value={setup.product_id} onChange={(v) => setSetup({ ...setup, product_id: v })} placeholder="Choose a product"
                    options={products.map((p) => ({ value: p.id, label: p.name }))} />
                  <Select label="Sample 2 (optional, to compare two)" value={setup.product_b_id} onChange={(v) => setSetup({ ...setup, product_b_id: v })} placeholder="None: test one sample"
                    options={products.filter((p) => String(p.id) !== setup.product_id).map((p) => ({ value: p.id, label: p.name }))} />
                  <p className="text-sm text-ink-soft">Consumers will see neutral codes like “Sample 417”, never the product names.</p>
                </>
              )}
              {template.needs === "concepts" && ["a", "b"].map((k) => (
                <fieldset key={k} className="space-y-3 rounded-md bg-peach-100 p-4">
                  <legend className="px-1 font-medium">Concept {k.toUpperCase()}</legend>
                  <TextInput label="Name" value={setup[k].name} maxLength={60} onChange={(name) => setSetup({ ...setup, [k]: { ...setup[k], name } })} />
                  <TextInput label="One-line description" value={setup[k].description} maxLength={200} onChange={(description) => setSetup({ ...setup, [k]: { ...setup[k], description } })} />
                </fieldset>
              ))}
              <InlineError>{error}</InlineError>
              <Button size="lg" disabled={!canCreate} loading={busy} onClick={createDraft}>Create the questions</Button>
            </div>
          </Card>
        )}
        {!template && error && <InlineError onRetry={loadTemplates}>{error}</InlineError>}
      </div>
    );
  }

  // ------------------------------------------------------------------ step 3: edit and order the questions
  const isBlind = study.kind === "blind_test";
  return (
    <div className="mx-auto max-w-3xl space-y-6 pb-32">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Study builder · draft</p>
        <h1 ref={heading} tabIndex={-1} className="mt-1 text-4xl outline-none sm:text-5xl">{study.id ? "Edit draft" : "Review your study"}</h1>
      </header>

      <Card variant="solid" title="About this study" headingLevel={2}>
        <div className="space-y-4">
          <TextInput label="Study name (only you see this)" value={study.title} maxLength={120} onChange={(title) => setStudy({ ...study, title })} />
          {isBlind && (
            <div className="rounded-md bg-peach-100 p-3">
              <p className="text-sm font-medium">Consumers will see</p>
              <p>{study.public_title}</p>
              <p className="mt-1 text-sm text-ink-soft">Product names stay hidden, so opinions are about the formula and not the brand.</p>
            </div>
          )}
          <TextInput label="What consumers read first" hint="One or two friendly sentences." value={study.description} maxLength={400} onChange={(description) => setStudy({ ...study, description })} />
        </div>
      </Card>

      <section aria-labelledby="qs-h" className="space-y-3">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <h2 id="qs-h" className="text-3xl">Questions ({study.questions.length})</h2>
          <p className="text-sm text-ink-soft">Drag the handle to reorder, or use Move up and Move down.</p>
        </div>
        <DndContext
          sensors={sensors} collisionDetection={closestCenter}
          accessibility={{ announcements, screenReaderInstructions: { draggable: "To pick up a question, press space or enter. Use the up and down arrow keys to move it, then press space or enter again to drop it. Press escape to cancel." } }}
          onDragEnd={({ active, over }) => { if (over && active.id !== over.id) reorder(ids.indexOf(active.id), ids.indexOf(over.id)); }}
        >
          <SortableContext items={ids} strategy={verticalListSortingStrategy}>
            <ol className="space-y-3">
              {study.questions.map((q, i) => (
                <QuestionEditor
                  key={q.uid} q={q} index={i} total={study.questions.length}
                  onChange={(next) => setStudy((s) => ({ ...s, questions: s.questions.map((x) => (x.uid === q.uid ? next : x)) }))}
                  onMove={(d) => reorder(i, i + d)}
                  onRemove={() => setStudy((s) => ({ ...s, questions: s.questions.filter((x) => x.uid !== q.uid) }))}
                />
              ))}
            </ol>
          </SortableContext>
        </DndContext>

        <Card variant="flat" className="!p-4">
          <h3 className="text-xl">Add a question</h3>
          <div className="mt-3 flex flex-wrap gap-2">
            {Object.keys(NEW_QUESTION).map((k) => (
              <Button key={k} size="sm" variant="secondary" disabled={study.questions.length >= 25}
                onClick={() => setStudy((s) => ({ ...s, questions: [...s.questions, withUid({ ...NEW_QUESTION[k], config: structuredClone(NEW_QUESTION[k].config), arm: null, product_id: null, formula_property: null })] }))}>
                + {ADD_LABEL[k]}
              </Button>
            ))}
          </div>
        </Card>
      </section>

      <div className="fixed inset-x-0 bottom-0 z-40 border-t border-control/30 bg-peach-200/90 backdrop-blur">
        <div className="mx-auto flex max-w-3xl flex-wrap items-center gap-3 px-5 pb-[max(1rem,env(safe-area-inset-bottom))] pt-4">
          <p className="min-w-0 flex-1 text-sm" role="status" aria-live="polite">
            {error ? <span role="alert" className="text-danger">{error}</span> : notice ?? "Not saved yet."}
          </p>
          <Link to="/insights/studies" className="inline-flex min-h-[48px] items-center rounded-full px-4 text-sm font-medium hover:bg-peach-200">Studies</Link>
          <Button variant="secondary" loading={busy && !publishOpen} onClick={save}>Save draft</Button>
          <Button onClick={() => { setPublishError(null); setPublishOpen(true); }}>Publish…</Button>
        </div>
      </div>

      <AudienceModal open={publishOpen} onClose={() => setPublishOpen(false)} onPublish={publish} busy={busy && publishOpen} error={publishError} />
    </div>
  );
}
