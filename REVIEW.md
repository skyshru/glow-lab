# Glow Lab: project review (22 Dec 2026)

A skeptical engineering and UX review of the whole prototype, with what was fixed. Everything here is about a **prototype on fictional data**.
How it was checked: the real `npm run dev` path with a live Gemini key, plus several hundred automated checks (backend API, a real browser on phone and desktop,
axe accessibility, a keyboard-only sweep of every screen, a privacy audit and a skin-tone bias probe).

## 1. Bugs found by running it end to end, and fixed

| # | Bug | How it showed up | Fix |
| --- | --- | --- | --- |
| 1 | **Two identical AI requests at once crashed with HTTP 500** (database "UNIQUE constraint failed") | Only visible with real Gemini and a cold cache: React's development double-mount sent the same request twice, so the Themes page and the Brief failed. A double-click or a second tab would do the same in production. | Identical requests now take turns, so the second reuses the first answer (one Gemini call instead of two). A duplicate save is handled instead of crashing. |
| 2 | **Ask Glow kept the previous question's product** for a question that compares products ("Which product do sensitive-skin people like least?") and said it "looked at" the serum | Live run | Cross-product questions no longer inherit the earlier product. A real follow-up ("and for dry skin?") still does. |
| 3 | **Brief crashed** ("This screen hit a problem") when the server's reply lacked a newly added field | A stale server during the review | The page tolerates a missing field. (The crash boundary did its job: the header kept working.) |
| 4 | **Two simultaneous first decisions on one insight** could collide on save; SQLite could answer "database is locked" under concurrent use | Concurrency test | Collision handled by retrying as an update. SQLite now runs in WAL mode with a 5-second busy timeout. |
| 5 | **Photo metadata survived a direct API upload** (the browser strips it, the server did not) | Privacy audit | The server re-encodes every photo: no GPS, camera make or serial survives; it must be a real image; maximum 1,600 px. |
| 6 | **Emails, phone numbers and @handles typed into free text went to Gemini and onto screens** | Privacy audit | Redacted once, where comments are loaded, so nothing downstream sees them. Consumers are also told not to type personal details. |
| 7 | The comment sample sent to Gemini **under-represented deep skin tones** (23% of the sample against 28% of the reviews for the sunscreen) | Bias probe | The sample is balanced by star rating **and** skin-tone band (now within 1 point). |
| 8 | `http://127.0.0.1:5173` is refused (Vite listens on `localhost` only) | Dev run | Documented: open `http://localhost:5173`. (Left as is on purpose: opening it to the network would expose an app with no sign-in.) |

Also tidied: unused imports. No other crash, console error or failed check turned up across the consumer, Insights, Glow AI and Scientist flows.

## 2. Top 10 usability problems

| # | Problem (seen on a phone-sized screen unless stated) | Status |
| --- | --- | --- |
| 1 | The header (logo, role switcher, role menu) took three to four rows, about a third of the first screen | **Fixed**: two rows; the role menu is one swipeable row on phones |
| 2 | While answering a test, the demo menu and footer stayed visible, and the footer collided with the sticky Back / Continue bar | **Fixed**: the menu and footer step aside during a test |
| 3 | The Brief offered "Run the AI again" when no AI was running (no key), a button that cannot do anything | **Fixed**: hidden without a key; "Try the AI again" appears when Gemini failed and a fallback was shown |
| 4 | Glow AI's three tabs wrapped onto two rows | **Fixed** |
| 5 | The Insight board showed nine equal cards with no hint where to begin | **Fixed**: "Start here" marks the strongest insight nobody has reviewed |
| 6 | Long AI waits (12 to 15 s typical, up to about a minute when Gemini is busy) show only a spinner | Partly fixed (elapsed seconds and an explanation). Still open: a "show the rule-based brief now" option |
| 7 | Insights dashboard, phone: export buttons, study tabs and filters come before the first number | Open (the "3 clicks" claims depend on the export buttons being visible, so this needs a design decision) |
| 8 | Scientist jargon (viscosity, star gap, confidence, Voice-to-Formula) has no glossary or tooltips | Open |
| 9 | Demo sign-in buttons say "Continue as GL-C0015", a code instead of the persona shown above it | Open (low) |
| 10 | Decisions have no confirmation or undo message; "Rejected" is one tap (pressing it again clears it, and History keeps everything, but this is not discoverable) | Open |

Not tested: real consumers or real scientists using it. Nine of these ten come from an expert walk-through and automated checks, which find friction but not what real
people misunderstand. A usability test with five consumers and five scientists is the next step.

## 3. Privacy check

| Question | Result |
| --- | --- |
| Is any real personal data stored? | **No.** The schema has no column that could hold a name, email, phone, address, date of birth, IP address or location. Consumers are codes (`GL-C0001`…), locations are city level, and a scan of every text column in the seeded data found no email, phone number, link or @handle. All 300 people are generated. |
| Do photos stay local? | **Yes.** There are no photos in the seed data. A photo is accepted only with a ticked consent box, is re-encoded on the server (hidden metadata removed), is stored under a random name in `backend/data/uploads` on the machine that runs the app, and is deleted when consent is withdrawn. It is reachable only through its random photo link, which the owner's diary uses. The Insights, Scientist, summary and CSV endpoints never expose photos, and nothing about photos is sent to Gemini (checked by reading every request the app made to a mock Gemini). |
| What reaches Gemini? | Comment text (with email, phone, link and @handle redacted), star ratings, skin type and computed statistics. Never consumer codes, photos or the API key (the key travels in a request header, not the URL, and never reaches the browser). On the free tier Google may use this content, so use mock data only. |
| Residual risks | **Names typed into free text cannot be detected reliably.** The consumer text boxes ask people not to type them; production needs a proper PII-detection service. **Prototype sign-in is a demo picker:** anyone who knows a consumer code can read that person's diary, and the Insights, AI and Scientist APIs need no sign-in. **Photo links** are unguessable (128-bit random names) but not signed or expiring. On a hosted free tier the photo disk is ephemeral and shared with the app. |

## 4. AI bias and fairness

The mock data was probed per skin-tone band (Fitzpatrick I-II light, III-IV medium, V-VI deep; the data is deliberately patterned, so these are findings about the
*prototype's* data, shown to prove the check works):

- **Representation is uneven:** medium tones are 52% of the reviews, deep 30%, light 18% (the sunscreen has 16% light). Pooled averages lean towards medium tones.
- **The pooled view hid a skin-tone problem.** For the sunscreen, "white cast" appears in **36% of deep-tone reviews, 7% of medium and 0% of light**, but the brief said only "14% of reviews". Deep-tone reviewers rate it **3.33 stars against 4.06** for light.
  None of the four formula properties addresses white cast.
- **A tweak can point opposite ways by tone.** For the serum, the oil-phase evidence says raise it for light tones and lower it for deep tones. The pooled brief showed neither.
- **The first lever to try differs by tone** for all three products (for example, deep-tone sunscreen reviewers lead with fragrance, everyone else with viscosity).
- **What the AI reads was skewed** towards the biggest group (see bug 7).

What now exists: every Insight Brief runs a **skin-tone check** (computed in code, not by the AI) and puts what it finds in the Risks section and the PDF: thinly represented bands, rating gaps of 0.3 stars or more,
tweaks that point opposite ways, a different first lever, and words used far more by one band, each with its numbers. Bands with fewer than 60 reviews are not compared. A "What this analysis can and can't tell you" note
sits under Glow AI and in every brief.

**Limitations to keep in mind** (also in the app and README):
1. Fitzpatrick type describes sun reaction, not skin colour; it is a rough, self-reported proxy, and three bands hide a lot of variety.
2. The check is a screening aid on small groups, not a significance test. With about 150 reviews per band, a 0.3-star difference can be chance.
3. Only 22 English vocabulary words can be linked to formula properties, so concerns outside it (for example "ashy" or "doesn't blend") are invisible to the recommendations, and comments in other languages are under-read.
4. Voice-to-text can mishear accents. Gemini can mislabel a theme or smooth over a minority view. It is blocked from changing numbers and from inventing quotes, but not from choosing which themes to name.
5. Associations in review data are not causes. A tweak that helps one group can hurt another, which is why every tweak needs a bench trial with panels that include every band.
6. This is not a substitute for a formal fairness evaluation, which needs real data and a defined set of groups and metrics.

## 5. What is built, what is mocked, and what production needs

### Built (real code, tested)
- **Consumer:** demo sign-in, product tests (one question per screen, autosave, voice input), daily skin diary with streaks and consent-gated photos.
- **Insights Specialist:** live dashboard with filters, automatic findings, charts with table views, CSV export, Study Builder with three templates, drag or keyboard reordering, audience targeting and publishing.
- **Glow AI (Gemini):** themes, Voice-to-Formula, Ask Glow; grounded in the database, quotes and numbers computed in code, labelled, cached, with a four-step fallback ending in clearly labelled rule-based samples.
- **Scientist:** insight board, Insight Brief (needs, evidence, tweaks, risks, skin-tone check) with PDF export, Tested / Adopted / Rejected decisions saved with history.
- **Shared:** design system, role switcher and one navigation bar, loading / empty / error states, offline banner, keyboard and screen-reader support, phone-first layouts.

### Mocked or simplified
- **All people and data:** 300 consumers, 1,500 reviews, past study responses and the three products with their formula attributes are generated, with planted patterns. The 22-word vocabulary and its links to formula properties are hand-written.
- **Sign-in and roles:** a demo picker and a switcher. No passwords, no enforcement of who may call which API.
- **Voice:** the browser's built-in speech service (it may send audio to the browser vendor).
- **AI:** Gemini's free tier, with free-tier limits, model names that change, and Google's free-tier data terms.
- **Hosting:** Render free tier with an ephemeral disk (re-seeds at start-up). The Docker image and the deploy have not been run.
- **Statistics:** simple association measures with a hand-built 0 to 100 confidence score. No confidence intervals, no correction for many comparisons, no causal testing.

### From prototype to production
1. **Identity and access:** real sign-in (SSO) for staff; consumer accounts with per-person sessions; server-enforced roles on every endpoint; rate limiting; audit log; signed, expiring photo links; HTTPS; secrets in a vault; CORS locked down.
2. **Privacy and legal:** a data-protection impact assessment, consent records with versions, retention and deletion (erasure and export on request), regional data residency, an age gate, a data-processing agreement with the AI vendor and a **paid AI tier or private deployment with no-training terms**, PII detection for free text, encrypted storage and malware scanning for photos. Skin photos need special care.
3. **Data:** replace SQLite with Postgres and migrations; real study, review and consumer pipelines; backups; a vocabulary owned by sensory scientists and extended (and translated) with them; real formula attributes from your formulation system (PLM / LIMS), not three hand-typed rows.
4. **Analysis quality:** confidence intervals, multiple-comparison control and minimum sample sizes; per-group fairness metrics agreed with R&D and ethics; validate tweak suggestions against actual bench and panel results; keep a golden question set and re-run it whenever the model or prompts change.
5. **AI operations:** pin and version models and prompts, log prompts and outputs for audit, monitor cost and quota, a shared cache, human review before anything leaves the team.
6. **Engineering:** move the ad-hoc test suites into CI with type checks; error tracking and monitoring; load testing and pre-computed analyses; a staging environment; upgrade `react-router` to v7 and Vite to a current release (npm audit flags `react-router` 6.x as high, which does not affect this app because it never redirects to user-supplied addresses, and the Vite dev server as moderate); dependency scanning.
7. **Product and UX:** a usability study with real consumers and scientists; a glossary for scientific terms; localisation; workflow integration (tickets, notifications, comments, multi-user decisions); a human accessibility audit with assistive-technology users.
