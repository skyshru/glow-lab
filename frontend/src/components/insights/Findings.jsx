import { Button, Card } from "../ui";

/** Automatic findings: a group whose average rating differs from everyone else's by half a star or more.
 *  "Look at this group" applies the filter: from finding to detail in one click. */
export default function Findings({ findings, onFocus }) {
  if (!findings.length) return null;
  return (
    <section aria-labelledby="findings-h" className="space-y-3">
      <div>
        <h2 id="findings-h" className="text-3xl">What stands out</h2>
        <p className="text-sm text-ink-soft">Groups of at least 10 people whose rating differs from everyone else's by half a star or more.</p>
      </div>
      <ul className="grid gap-3 lg:grid-cols-2">
        {findings.map((f) => (
          <li key={`${f.study_id}-${f.dimension}-${f.segment}-${f.subject}`}>
            <Card variant="peach" className="flex h-full flex-col !p-5">
              <p className="text-lg leading-snug">{f.text}</p>
              <p className="mt-1 text-sm text-ink-soft">{f.n} people in the group, {f.n_rest} in the comparison.</p>
              <Button size="sm" variant="secondary" className="mt-4 self-start" onClick={() => onFocus(f)}>
                Look at {f.segment_label.toLowerCase()} only
              </Button>
            </Card>
          </li>
        ))}
      </ul>
    </section>
  );
}
