import { useCallback, useEffect, useRef, useState } from "react";

const MESSAGES = {
  "not-allowed": "Microphone access is blocked. You can type your answer instead.",
  "service-not-allowed": "Voice typing isn't allowed in this browser. You can type instead.",
  "audio-capture": "We couldn't find a microphone. You can type instead.",
  network: "Voice typing needs an internet connection in this browser. You can type instead.",
  "no-speech": "We didn't hear anything. Tap the microphone to try again.",
  "language-not-supported": "That language isn't supported for voice typing here.",
};

const join = (base, spoken) => [base.trim(), spoken.trim()].filter(Boolean).join(" ");

/** Browser voice-to-text (Web Speech API). Works in Chrome, Edge and Safari; not in Firefox.
 *  start({ lang, base, onUpdate }): onUpdate(fullText) is called as words arrive, with `base` kept in front. */
export default function useSpeechToText() {
  const Ctor = typeof window !== "undefined" ? window.SpeechRecognition || window.webkitSpeechRecognition : null;
  const [listening, setListening] = useState(false);
  const [error, setError] = useState(null);
  const recRef = useRef(null);

  const stop = useCallback(() => recRef.current?.stop(), []);

  const start = useCallback(
    ({ lang, base, onUpdate }) => {
      if (!Ctor) return;
      setError(null);
      const rec = new Ctor();
      rec.lang = lang;
      rec.interimResults = true;
      rec.continuous = true;
      rec.onstart = () => setListening(true);
      rec.onresult = (e) => {
        let spoken = "";
        for (let i = 0; i < e.results.length; i++) spoken += e.results[i][0].transcript;
        onUpdate(join(base, spoken));
      };
      rec.onerror = (e) => {
        if (e.error !== "aborted") setError(MESSAGES[e.error] ?? "Voice typing stopped unexpectedly. You can type instead.");
      };
      rec.onend = () => {
        setListening(false);
        recRef.current = null;
      };
      recRef.current = rec;
      try {
        rec.start();
      } catch {
        setError("Voice typing couldn't start. You can type instead.");
      }
    },
    [Ctor]
  );

  useEffect(() => () => recRef.current?.abort?.(), []);

  return { supported: Boolean(Ctor), listening, error, start, stop };
}
