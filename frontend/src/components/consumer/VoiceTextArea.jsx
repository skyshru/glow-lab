import { useState } from "react";
import useSpeechToText from "../../hooks/useSpeechToText.js";
import { TextArea } from "../ui";

const LANGUAGES = [
  { code: "en-IN", label: "English (India)" },
  { code: "en-GB", label: "English (UK)" },
  { code: "en-US", label: "English (US)" },
  { code: "hi-IN", label: "हिन्दी (Hindi)" },
];

/** Text box with an optional microphone. onChange(text, usedVoice). */
export default function VoiceTextArea({ label, hideLabel, value, usedVoice, onChange, maxLength = 600, rows, placeholder }) {
  const { supported, listening, error, start, stop } = useSpeechToText();
  const [lang, setLang] = useState("en-IN");
  const [voiceUsed, setVoiceUsed] = useState(Boolean(usedVoice));

  const toggle = () => {
    if (listening) return stop();
    start({
      lang,
      base: value,
      onUpdate: (text) => {
        setVoiceUsed(true);
        onChange(text.slice(0, maxLength), true);
      },
    });
  };

  const actions = supported ? (
    <div className="flex flex-wrap items-center gap-3">
      <button
        type="button"
        onClick={toggle}
        aria-pressed={listening}
        className={`inline-flex min-h-[48px] items-center gap-2 rounded-full border px-5 text-base font-medium transition ${
          listening ? "border-ink bg-ink text-cream-50" : "border-control bg-cream-50 hover:bg-cream-100"
        }`}
      >
        <span aria-hidden="true" className={listening ? "animate-pulse" : ""}>🎙️</span>
        {listening ? "Stop listening" : "Speak your answer"}
      </button>
      <label className="flex items-center gap-2 text-sm text-ink-soft">
        <span className="sr-only sm:not-sr-only">Language</span>
        <select
          value={lang}
          onChange={(e) => setLang(e.target.value)}
          disabled={listening}
          aria-label="Voice language"
          className="min-h-[44px] rounded-md border border-control bg-cream-50 px-3 text-base text-ink"
        >
          {LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
        </select>
      </label>
    </div>
  ) : null;

  return (
    <div>
      <TextArea
        label={label}
        hideLabel={hideLabel}
        value={value}
        maxLength={maxLength}
        rows={rows}
        placeholder={placeholder}
        onChange={(text) => onChange(text, voiceUsed)}
        actions={actions}
      />
      <p className="mt-2 text-sm text-ink-soft">Please don't include your name, phone number or email. Our scientists read these comments.</p>
      <div className="mt-3 space-y-1 text-sm text-ink-soft" aria-live="polite">
        {listening && <p className="font-medium text-ink">Listening… speak now, then tap “Stop listening”.</p>}
        {error && <p role="alert" className="text-danger">{error}</p>}
        {!supported && <p>Voice typing isn't available in this browser (it works in Chrome, Edge and Safari). Please type your answer.</p>}
        {supported && !listening && !error && (
          <p>Your browser turns your voice into text, and it may use an online speech service to do that. Only the text is saved here, never the audio.</p>
        )}
      </div>
    </div>
  );
}
