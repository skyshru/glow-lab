import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import VoiceTextArea from "../../components/consumer/VoiceTextArea.jsx";
import ThankYou from "../../components/consumer/ThankYou.jsx";
import { Button, Card, Checkbox, EmojiRating, ErrorState, LoadingState } from "../../components/ui";
import { api, localDate } from "../../lib/api.js";
import { resizeToJpeg } from "../../lib/image.js";

const MOOD = [
  { value: 1, emoji: "😞", label: "Rough" }, { value: 2, emoji: "🙁", label: "Low" }, { value: 3, emoji: "😐", label: "Okay" },
  { value: 4, emoji: "🙂", label: "Good" }, { value: 5, emoji: "😄", label: "Great" },
];
const SKIN = [
  { value: 1, emoji: "😣", label: "Irritated" }, { value: 2, emoji: "😕", label: "Dry or tight" }, { value: 3, emoji: "😐", label: "Okay" },
  { value: 4, emoji: "🙂", label: "Good" }, { value: 5, emoji: "✨", label: "Glowing" },
];
const FACE = Object.fromEntries(MOOD.map((m) => [m.value, m.emoji]));

export default function Diary() {
  const [overview, setOverview] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const [mood, setMood] = useState(null);
  const [skin, setSkin] = useState(null);
  const [note, setNote] = useState("");
  const [noteVoice, setNoteVoice] = useState(false);
  const [consent, setConsent] = useState(false);
  const [photo, setPhoto] = useState(null); // new photo, already shrunk: { blob, url }
  const [existingUrl, setExistingUrl] = useState(null);
  const [removeExisting, setRemoveExisting] = useState(false);
  const [photoError, setPhotoError] = useState(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [savedResult, setSavedResult] = useState(null);
  const cameraRef = useRef(null);
  const galleryRef = useRef(null);

  useEffect(() => {
    let live = true;
    api.get(`/consumer/diary?today=${localDate()}`)
      .then((o) => {
        if (!live) return;
        setOverview(o);
        const t = o.today;
        if (t) {
          setMood(t.mood); setSkin(t.skin_rating); setNote(t.note ?? ""); setNoteVoice(t.note_via_voice);
          setConsent(t.photo_consent); setExistingUrl(t.photo_url);
        }
      })
      .catch((e) => live && e.status !== 401 && setLoadError(e.message));
    return () => { live = false; };
  }, [attempt]);

  useEffect(() => () => photo && URL.revokeObjectURL(photo.url), [photo]);

  const pickPhoto = async (file) => {
    if (!file) return;
    setPhotoError(null);
    try {
      const blob = await resizeToJpeg(file);
      setPhoto({ blob, url: URL.createObjectURL(blob) });
      setRemoveExisting(true);
    } catch (e) {
      setPhotoError(e.message);
    }
  };

  const clearPhoto = () => { setPhoto(null); setRemoveExisting(true); };
  const onConsent = (on) => {
    setConsent(on);
    if (!on) setPhoto(null); // withdrawing consent drops the photo; the server deletes the stored one on save
  };

  const save = async () => {
    setSaving(true); setError(null);
    const form = new FormData();
    form.set("mood", mood); form.set("skin_rating", skin); form.set("entry_date", localDate());
    form.set("note", note); form.set("note_via_voice", noteVoice); form.set("photo_consent", consent);
    form.set("remove_photo", removeExisting);
    if (consent && photo) form.set("photo", photo.blob, "skin.jpg");
    try {
      await api.postForm("/consumer/diary", form);
      const o = await api.get(`/consumer/diary?today=${localDate()}`);
      setSavedResult(o);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  if (loadError) return (
    <ErrorState title="We couldn't open your diary" message={loadError} onRetry={() => { setLoadError(null); setAttempt((n) => n + 1); }}
      action={<Button as={Link} to="/consumer" variant="secondary">Back to my studies</Button>} />
  );
  if (!overview) return <LoadingState size={80} label="Loading your diary" />;

  if (savedResult) {
    const n = savedResult.streak;
    return (
      <ThankYou
        heading="Saved!"
        message="Thanks for checking in. Every entry helps us see how your skin changes over time."
        details={n > 1 ? `That's a ${n}-day streak. Keep it glowing.` : "Come back tomorrow to start a streak."}
        primary={{ to: "/consumer", label: "Back to my studies" }}
      />
    );
  }

  const shownPhoto = photo?.url ?? (existingUrl && !removeExisting ? existingUrl : null);
  const ready = mood != null && skin != null;

  return (
    <div className="mx-auto max-w-xl space-y-6 pb-12">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-gold-text">Daily skin diary</p>
        <h1 className="mt-2 text-4xl sm:text-5xl">{overview.today ? "Update today's entry" : "How are you today?"}</h1>
        <p className="mt-2 text-ink-soft">It takes about a minute. Only the first two questions are needed.</p>
      </header>

      <Card variant="glass" title="How are you feeling?" headingLevel={2}>
        <EmojiRating size="lg" legend="How are you feeling today?" hideLegend options={MOOD} value={mood} onChange={setMood} />
      </Card>
      <Card variant="glass" title="How does your skin feel?" headingLevel={2}>
        <EmojiRating size="lg" legend="How does your skin feel today?" hideLegend options={SKIN} value={skin} onChange={setSkin} />
      </Card>

      <Card variant="glass" title="Anything to note?" headingLevel={2} eyebrow="Optional">
        <VoiceTextArea label="Notes about your skin today" hideLabel value={note} usedVoice={noteVoice} rows={3}
          placeholder="For example: new product, breakout, very dry in the AC…"
          onChange={(text, voice) => { setNote(text); setNoteVoice(voice); }} />
      </Card>

      <Card variant="glass" title="Add a photo" headingLevel={2} eyebrow="Optional">
        <Checkbox
          checked={consent}
          onChange={onConsent}
          label="I agree to Glow Lab storing my photo"
          description="Only the Glow Lab team can see it, and it helps scientists understand how my skin changes. In this prototype it is saved on this computer only. I can remove it any time by unticking this box and saving."
        />
        {consent && (
          <div className="mt-6 space-y-4">
            {shownPhoto && (
              <div className="flex items-center gap-4">
                <img src={shownPhoto} alt="Your skin photo for today" className="h-28 w-28 rounded-md border border-control object-cover" />
                <Button variant="secondary" size="sm" onClick={clearPhoto}>Remove photo</Button>
              </div>
            )}
            <div className="flex flex-wrap gap-3">
              <Button variant="secondary" onClick={() => cameraRef.current?.click()}>Take a photo</Button>
              <Button variant="secondary" onClick={() => galleryRef.current?.click()}>Choose a photo</Button>
              <input ref={cameraRef} type="file" accept="image/*" capture="user" hidden onChange={(e) => { pickPhoto(e.target.files[0]); e.target.value = ""; }} data-testid="camera-input" />
              <input ref={galleryRef} type="file" accept="image/*" hidden onChange={(e) => { pickPhoto(e.target.files[0]); e.target.value = ""; }} data-testid="gallery-input" />
            </div>
            <p className="text-sm text-ink-soft">Photos are shrunk on your device first, which also removes hidden details like your location. For this demo, please use a sample image rather than a real photo of yourself.</p>
            {photoError && <p role="alert" className="text-danger">{photoError}</p>}
          </div>
        )}
      </Card>

      {error && <p role="alert" className="rounded-md bg-cream-50 p-3 text-danger">{error}</p>}
      <Button size="lg" className="w-full" disabled={!ready} loading={saving} onClick={save}>
        {ready ? "Save today's entry" : "Pick a face for both questions"}
      </Button>

      {overview.recent.length > 0 && (
        <section aria-labelledby="recent-h" className="pt-4">
          <h2 id="recent-h" className="text-2xl">Recent entries</h2>
          <ul className="mt-3 space-y-2">
            {overview.recent.map((e) => (
              <li key={e.id} className="flex items-center justify-between gap-3 rounded-md bg-cream-50 px-4 py-3">
                <span className="font-medium">{new Date(`${e.entry_date}T12:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}</span>
                <span className="flex items-center gap-3 text-sm text-ink-soft">
                  <span><span aria-hidden="true">{FACE[e.mood]}</span> mood {e.mood}/5</span>
                  <span>skin {e.skin_rating}/5</span>
                  {e.photo_url && <img src={e.photo_url} alt="" className="h-9 w-9 rounded object-cover" />}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
