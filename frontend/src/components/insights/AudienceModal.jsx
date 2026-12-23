import { useEffect, useState } from "react";
import { Button, Modal } from "../ui";
import { api } from "../../lib/api.js";
import { AGE_BANDS, REGION_GROUPS, SKIN_TYPES } from "../../lib/segments.js";
import FilterChips from "./FilterChips.jsx";

const flip = (list, v) => (list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);

/** Who gets invited. Leave a group empty to include everyone in it. The count updates as you choose. */
export default function AudienceModal({ open, onClose, onPublish, busy, error }) {
  const [aud, setAud] = useState({ skin_types: [], age_bands: [], regions: [] });
  const [count, setCount] = useState(null);

  useEffect(() => {
    if (!open) return;
    let live = true;
    const t = setTimeout(() => api.post("/insights/audience/preview", aud).then((r) => live && setCount(r.count)).catch(() => {}), 200);
    return () => { live = false; clearTimeout(t); };
  }, [open, aud]);

  return (
    <Modal
      open={open} onClose={onClose} title="Who should take part?" className="max-h-[90vh] max-w-2xl overflow-y-auto"
      footer={<>
        <Button variant="ghost" onClick={onClose}>Cancel</Button>
        <Button loading={busy} disabled={count === 0} onClick={() => onPublish(aud)}>
          {count == null ? "Publish" : `Publish to ${count} ${count === 1 ? "consumer" : "consumers"}`}
        </Button>
      </>}
    >
      <p>Consumers you choose will see this study on their home screen straight away. Leave a group empty to include everyone.</p>
      <div className="mt-5 space-y-5 text-ink">
        <FilterChips legend="Skin type" options={SKIN_TYPES} selected={aud.skin_types} showCounts={false} onToggle={(v) => setAud((a) => ({ ...a, skin_types: flip(a.skin_types, v) }))} />
        <FilterChips legend="Age" options={AGE_BANDS} selected={aud.age_bands} showCounts={false} onToggle={(v) => setAud((a) => ({ ...a, age_bands: flip(a.age_bands, v) }))} />
        <FilterChips legend="Region" options={REGION_GROUPS} selected={aud.regions} showCounts={false} onToggle={(v) => setAud((a) => ({ ...a, regions: flip(a.regions, v) }))} />
      </div>
      <p className="mt-5 font-medium text-ink" role="status">
        {count == null ? "Counting…" : count === 0 ? "No consumers match. Widen the audience." : `${count} of 300 consumers will be invited.`}
      </p>
      {error && <p role="alert" className="mt-3 text-danger">{error}</p>}
    </Modal>
  );
}
