import { ChipSelect, ChoiceList, EmojiRating, Slider } from "../ui";
import VoiceTextArea from "./VoiceTextArea.jsx";

/** Renders the right input for a question. `answer` is { number, choices, text, via_voice } or undefined. */
export default function QuestionInput({ question: q, answer, onChange }) {
  const a = answer ?? {};
  switch (q.kind) {
    case "emoji":
      return (
        <EmojiRating size="lg" legend={q.prompt} hideLegend options={q.config.options}
          value={a.number ?? null} onChange={(number) => onChange({ number })} />
      );
    case "slider":
      return (
        <Slider size="lg" label={q.prompt} hideLabel min={q.config.min} max={q.config.max} step={q.config.step}
          minLabel={q.config.min_label} maxLabel={q.config.max_label}
          value={a.number ?? null} onChange={(number) => onChange({ number })} />
      );
    case "single":
      return (
        <ChoiceList legend={q.prompt} hideLegend options={q.config.options}
          value={a.choices?.[0] ?? null} onChange={(v) => onChange({ choices: [v] })} />
      );
    case "multi":
      return (
        <ChipSelect legend={q.prompt} hideLegend options={q.config.options} max={q.config.max_select ?? 4}
          value={a.choices ?? []} onChange={(choices) => onChange({ choices })} />
      );
    case "text":
      return (
        <VoiceTextArea label={q.prompt} hideLabel maxLength={q.config.max_length ?? 600}
          placeholder="Type here, or tap the microphone…"
          value={a.text ?? ""} usedVoice={a.via_voice}
          onChange={(text, via_voice) => onChange({ text, via_voice })} />
      );
    default:
      return null;
  }
}

/** Has the person given a usable answer? Mirrors the server's rules. */
export function isAnswered(q, a) {
  if (!a) return false;
  switch (q.kind) {
    case "emoji":
    case "slider": return a.number != null;
    case "single": return a.choices?.length === 1;
    case "multi": return (a.choices?.length ?? 0) >= 1;
    case "text": return (a.text ?? "").trim().length > 0;
    default: return false;
  }
}
