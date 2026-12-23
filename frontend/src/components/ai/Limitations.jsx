/** Plain-language limits of the analysis, so nobody reads more into it than it can bear. Collapsed by default, one tap to open. */
export default function Limitations({ className = "" }) {
  return (
    <details className={`rounded-lg border border-peach-500 bg-cream-50 p-4 sm:p-5 ${className}`}>
      <summary className="min-h-[44px] cursor-pointer py-2 text-lg font-semibold">What this analysis can and can't tell you</summary>
      <ul className="mt-2 list-disc space-y-2 pl-5">
        <li><strong className="font-semibold">All of it is fictional.</strong> Every consumer, review and rating in Glow Lab is mock data made for this prototype. Do not use it for real decisions.</li>
        <li><strong className="font-semibold">Associations, not causes.</strong> A word that goes with lower ratings does not prove the formula caused it. Confirm every tweak in a bench trial and a consumer panel.</li>
        <li><strong className="font-semibold">Skin tone.</strong> Bands group Fitzpatrick types (Light I–II, Medium III–IV, Deep V–VI). Fitzpatrick describes how skin reacts to sun, not its colour, so it is a rough stand-in, and it is self-reported. Pooled averages lean towards the biggest group (medium tones are about half the reviews), so each brief checks the bands separately and flags where they differ. Bands with fewer than 60 reviews are not compared, and the check is a screening aid, not a significance test.</li>
        <li><strong className="font-semibold">The vocabulary decides what can be seen.</strong> Formula suggestions only use the 22 English beauty words in our vocabulary table. A complaint that is not in it (for example &quot;ashy&quot; or &quot;doesn't blend&quot;) cannot be linked to a formula property, and comments in other languages, or voice-to-text that mishears an accent, are under-read.</li>
        <li><strong className="font-semibold">The AI can be wrong or smooth over minority views.</strong> Gemini groups comments and writes explanations. Counts, ratings and quotes come from the database, the comments it reads are balanced by star rating and skin tone, and any figure it writes that is not in the data is thrown away, but it can still mislabel a theme. Read the quotes.</li>
      </ul>
    </details>
  );
}
