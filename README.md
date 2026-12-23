# Glow Lab

A local prototype that turns consumer feedback (surveys, product diaries, reviews) into
formulation-ready insights for R&D scientists. Built for a L'Oréal Paris consumer insights team.

**Runs only on your PC. Mock data only. No real personal data.**

## Roles

| Role | What they do |
| --- | --- |
| **Consumer** | Answers surveys and product diaries |
| **Insights Specialist** | Builds studies, analyses results |
| **Scientist** | Reads the Insight Brief and records what the team decided about each formula tweak |

> Status: **all three roles are built**: Consumer experience, Insights Specialist workspace, Scientist view (Insight board, Insight Brief with PDF
> export, saved Tested / Adopted / Rejected decisions) and the Glow AI layer. Also in place: the design system (`/design`) and the seeded mock database
> (`/api/summary`). **Jump to the [5-minute demo script](#5-minute-demo-script).**

## Tech stack

| Layer | Choice | Why |
| --- | --- | --- |
| Front end | React 18 + Vite 5 + Tailwind CSS 3 | Fast dev loop, mobile-first utility styling |
| Back end | FastAPI (Python) + Uvicorn | Simple, typed, auto-generated API docs at `/docs` |
| Database | SQLite via SQLAlchemy 2 | One local file, nothing to install or administer |
| Launcher | `scripts/dev.mjs` (Node) | One command sets up and starts everything |

## Requirements

- **Node.js 18+** (developed on 18.16) and npm
- **Python 3.10+** (developed on 3.11)

## Run it

From this folder:

```
npm run dev
```

That's the only command. The first run takes a minute or two: it creates a Python virtual
environment (`backend/.venv`), installs back-end and front-end dependencies, then starts both
servers. Later runs start in seconds.

| What | URL |
| --- | --- |
| App | http://localhost:5173 |
| API docs (Swagger) | http://localhost:8000/docs |
| Health check | http://localhost:8000/api/health |

Press **Ctrl+C** to stop both servers.

You should see the "Hello Glow Lab" home page with the three role cards. To check the back end is up, open the health link above.
Open http://localhost:5173/design to see the design system.

## Consumer experience

Open http://localhost:5173 and choose **Consumer**.

- **Sign-in (prototype only):** pick one of four fictional demo consumers. There is no password; the browser
  just remembers which one you chose (and the API trusts it). A real deployment needs proper authentication.
- **Home:** a welcome and the studies you're invited to (new / in progress / completed), plus the diary card.
  A consumer is invited to the study of every product they reviewed in the seed data.
- **Product test:** one question per screen with a progress bar, big tap targets, emoji faces, sliders,
  single/multi choice (the word chips come from the shared beauty vocabulary) and an optional free-text
  question. Answers **save as you continue**, so you can leave and resume where you stopped. Sliders
  and required questions can't be skipped by accident; optional ones offer "Skip".
- **Voice answers:** the microphone uses your browser's Web Speech API (Chrome, Edge, Safari; not Firefox).
  The browser may send audio to an online speech service; only the transcribed **text** is saved, never audio.
  If it isn't supported or the microphone is blocked, the person is told and can type instead.
- **Daily skin diary:** mood and skin faces (required), a note (voice optional) and an optional photo.
  The **consent checkbox comes first**; without it there is no photo option, and unticking it later
  **deletes the stored photo**. Photos are shrunk to 1280px in the browser (which also removes GPS/EXIF data),
  checked on the server by their real file type (JPEG/PNG/WebP, max 5 MB), and stored under a random file name in
  `backend/data/uploads/` (git-ignored). On Render's free tier that folder is wiped on restart, like the database.
  The page asks people to use a sample image, not a real selfie, while this is a prototype.
- **Thank-you screens** with the serum-droplet animation after a test or a diary entry.

Studies, questions and answers live in the `studies`, `study_questions`, `participations`, `answers` and
`diary_entries` tables. Each slider question is tagged with the formula property it informs (viscosity, oil/water
ratio, fragrance level, pH), ready for the analysis phase. API: `/api/consumer/*` (see `/docs`).

## Insights Specialist workspace

Open http://localhost:5173 and choose **Insights Specialist** (prototype: no sign-in; a real deployment must
restrict `/api/insights/*` to staff accounts).

**Live dashboard** (`/insights`). Headline numbers, automatic findings, ratings, sensory profile, words, purchase
intent, comments and a question-by-question view, all for one slice of the data:
- **Study tabs** pick one study or all studies. **Filters** (skin type, skin tone band, age, region group) sit in one
  block above everything; every chart, number and table below re-renders for the same slice. Chips in one group
  are OR, across groups AND. Study and filters live in the URL, so any view can be bookmarked or shared.
- **Live:** refreshes every 10 seconds, so a consumer finishing a test appears without reloading. While it
  refreshes, the old numbers stay on screen, slightly dimmed.
- **Findings** ("What stands out") flag groups of at least 10 people whose rating is half a star or more from everyone
  else's, and apply that filter in one click.
- **Charts** use only design-system colours (`--chart-*` tokens, validated with `scripts/contrast.py` and the dataviz
  validator): one brown for a series, the darkest ink for emphasis, a one-hue ordinal ramp for ordered scales
  (ratings, purchase intent, heat map). Every chart has a hover/keyboard tooltip and a **Table view** switch.
- **Export:** "one row per answer" (long) or, with a study selected, "one row per person" (wide). Exports follow the
  current filters, open correctly in Excel (UTF-8 with BOM), contain only pseudonymous consumer codes, and neutralise
  spreadsheet formulas typed into free-text answers.

**Three clicks to any insight** (counted from the Home page, tested in a real browser):

| Insight | Clicks |
| --- | --- |
| Headline numbers, findings, ratings by group, words, intent, comments | 1 (Insights) |
| Why a finding happened ("Look at oily only") | 2 (Insights, finding button) |
| A study's sensory profile and every question's results, for one group | 3 (Insights, study tab, filter chip) |
| Export a study's results to CSV | 3 (Insights, study tab, export button) |

**Study Builder** (`/insights/studies/new`):
1. Choose a template: **Product survey** (the standard questionnaire for a product), **A/B concept test** (two
   concepts, each rated, then a head-to-head choice and a reason) or **Blind product test** (one or two samples
   with neutral codes such as "Sample 417"; product names never reach consumers, and prompts say "the sample").
2. Edit the questions. **Reorder by dragging the handle** (mouse or touch), by **keyboard** (focus the handle, Space,
   arrow keys, Space; screen readers get announcements), or with **Move up / Move down**. The saved order is
   exactly what consumers see. You can edit text, options, scale ends and add or remove questions.
3. **Save draft**, then **Publish** to an audience (skin type, age, region; the count updates as you choose).
   Published studies appear on those consumers' home screens and can't be edited, only closed.

Sliders are tagged with the formula property they inform and the direction (e.g. "tingling" informs pH, inversely),
ready for the analysis phase. Known limits: A/B concepts are always shown in the order A then B (no
counter-balancing yet), and the seeded past responses are mock data generated from the same patterns as the reviews.

## Glow AI (Gemini)

Three tools at **Glow AI** (`/ai`), in the menu bar for both the Insights Specialist and the Scientist, and one click from Home:

| Tool | What it does | Where the evidence comes from |
| --- | --- | --- |
| **Themes** | Groups open-text comments into themes with a sentiment and 2 to 3 supporting quotes | Gemini does the grouping. Counts, average stars, who is over-represented and the quotes are read from the database by comment id |
| **Formula ideas** (Voice-to-Formula) | Links consumer words to the four formula properties through the beauty vocabulary and suggests a first bench trial, with a confidence score | The statistics, the 0 to 100 confidence score (its four parts are shown) and the quotes are **computed in code**. Gemini only writes the explanation and may not change a number |
| **Ask Glow** | Chat grounded only in the database | We look up the facts first and number them [S1], [S2]…; Gemini may only use those and cite them; uncited answers are not shown |

Every output carries the label **"AI-generated, review before use"** and its evidence. Outputs that were *not* made by AI say
"Sample output, not AI-generated" instead.

### Turn it on (free)

1. Get a free key at <https://aistudio.google.com/apikey>.
2. Copy `.env.example` to `.env` in the project folder and paste the key after `GEMINI_API_KEY=`.
3. Restart `npm run dev` (the `.env` file is read at start-up). Open **Glow AI**: the badge should say *Gemini connected*;
   **Check the connection** makes one tiny test call.

The key is read from `.env` (or a real environment variable), is sent to Google in a request header, and never reaches the browser.
On Render, add `GEMINI_API_KEY` under *Environment*; never commit `.env`.

### What happens when AI isn't available

Each request falls through four steps and the screen says which one you are seeing:
1. **Saved AI answer**: identical requests are cached in the database, so repeat views cost no quota.
2. **Fresh Gemini answer**.
3. **Your last saved AI answer**, if Gemini fails (quota, bad key, offline).
4. **Sample**: built from the database by fixed rules (words grouped by vocabulary, the same evidence engine, a templated answer). No key is needed.

### Checks that stop the AI inventing things

- Comment and source ids the model returns are checked against what it was sent; unknown ids are dropped.
- Quotes on screen are copied from the database, never from model text.
- Figures in the model's wording that appear in none of its sources are flagged ("check these figures yourself").
- A suggestion's wording that contains an unknown figure is replaced by a plain template.
- Ask Glow corrects a false premise (try *"Why did the serum underperform with oily skin?"*: the data shows the **cream** is the weak spot with oily skin, not the serum).
- Comment text is treated as data: instructions hidden in a comment are not followed.

### Limits to know

- **Free-tier privacy:** Google may use free-tier API content to improve its products. That is fine for this mock data. **Do not point this at real consumer data** without a paid or enterprise agreement and a privacy review.
- **Free-tier quota is small** and Google changes it. The app caps itself at 40 live calls an hour (`GLOWLAB_AI_CALLS_PER_HOUR`) because there is no sign-in yet: anyone who can open the app can spend your quota. Staff sign-in is needed before a public deploy.
- **Models get retired and get busy.** The app tries `gemini-flash-latest`, then several Flash-Lite models, and moves on when one is retired (404) or busy (503). A busy spell can make a first request take 30-60 seconds; later ones reuse the model that worked. Set `GEMINI_MODEL` to pin one.
- Suggestions are **associations in review data**, not proof of cause, and the trial sizes (for example −15% viscosity) are starting points for the bench. The formulation cautions (such as vitamin C needing low pH) are static rules of thumb, labelled as not coming from the data.

## Scientist view

Choose **Scientist** on Home or in the **Demo role** switcher. Prototype: no sign-in; a real deployment must restrict `/api/scientist/*` to staff.

**Insight board** (`/scientist`). Every formula tweak the consumer data points to (nine of them in the seeded data), strongest evidence first, grouped by
product. An "insight" is one tweak, for example *Aqua Cushion Cream: lower the oil phase from 28% to 25.2%*. Each card shows the confidence score, the
top word behind it ("greasy" is used in 32% of reviews and those reviews average 0.9 stars lower) and the decision buttons. The board is computed
from the database, so it is instant and uses no Gemini quota.

**Decisions** are three buttons on each insight: **Tested**, **Adopted**, **Rejected**.
- Saved in the `insight_status` table the moment you press, so they survive reloads and restarts (but not `npm run seed`, which resets all mock data).
- Press the chosen button again to clear it. Add an optional note (up to 500 characters); every change is kept in a **History** list with the time and the demo role that made it.
- A decision is tied to what the insight *says* (`product:property:direction`), not to a row number, so it stays put when a brief is regenerated. It also keeps a
  snapshot of the headline, confidence and review count at the time. If the data later stops pointing to that tweak, the decision moves to **Earlier decisions** instead of vanishing.
- The same buttons appear on the board and inside the brief, and they always agree. Filter chips (All / Not reviewed / Tested / Adopted / Rejected) show the counts.

**Insight Brief** (`/scientist/brief/<product>`). One click on **Create Insight Brief** builds a page with four sections (from Home: Enter, Create Insight Brief, Download PDF = 3 clicks):

| Section | What it holds | Where it comes from |
| --- | --- | --- |
| 1. Top consumer needs | The three themes that matter most (what is wrong or missing; if a product has no negative themes it says "What consumers value most"), each with real quotes | Themes: Gemini groups, the database supplies counts, stars and quotes |
| 2. The evidence | Average stars by skin type and the table of words that move ratings (how often, stars with and without, star gap, which tweak it points to) | Computed from the database. No AI wrote these numbers |
| 3. Recommended formula tweaks | Headline, now and first trial, a 0 to 100 confidence score with its parts, rationale, trade-off, what to test, the evidence table, real comments, decision buttons | Numbers, evidence and the score are computed; Gemini writes only the explanation, and any wording containing a figure not in the data is replaced by a plain template |
| 4. The risks | Words a tweak may cost you, **who could lose out** (a skin type that uses the opposite-pulling words much more than average), low-confidence warnings, complaints no lever can fix (such as "white cast"), formulation cautions, and the limits of the method | Computed from the database, plus formulation rules of thumb that are labelled "rule of thumb, not from the data" |

Each AI-written section carries **"AI-generated, review before use"** and says which Gemini model and when; parts built by fixed rules say "Sample output, not AI-generated". The brief reuses the saved
answers from the Glow AI screens, so once those exist it costs no extra Gemini calls. **Run the AI again** asks Gemini afresh.

**PDF export.** **Download PDF** builds the PDF on the server from the same data as the page, so they always agree (A4, about four pages: title and label, needs with quotes, evidence tables,
each tweak with its status and note, risks, and a footer on every page: label, "Prototype built on fictional consumer data", page numbers). It uses only the standard PDF fonts, so there are no
font files to ship, and the label is printed on the first page and the last. Characters outside Western European text (emoji, for example) are dropped from the PDF.

Known limits: associations in review data, not proof of cause; the tweak sizes are first-trial starting points; one brief per product (no skin-type scope yet); no sign-in, so any visitor
can record a decision (the `by` field only records which demo role pressed the button).

## Roles, navigation and polish

- **One navigation bar for all three roles.** The top bar has the logo and a **Demo role** switcher (Consumer, Insights, Scientist). Under it, a menu bar in the same place and style
  shows that role's pages: Consumer (My studies, Skin diary), Insights (Dashboard, Studies, New study, Glow AI), Scientist (Insight board, Insight Brief, Glow AI). Glow AI is shared and keeps the role you came from.
  The list lives in `frontend/src/lib/roles.js`, so adding a page is one line. The role is not a security setting: it only changes what the demo shows.
- **Loading, empty and error states** use three shared components (`LoadingState`, `EmptyState`, `ErrorState`/`InlineError`). Every screen that reads data shows a loader (with a reassuring second line when
  Gemini is slow), says what to do when there is nothing to show, and on failure says what happened in plain words with a **Try again** button. Network loss, a server error, a request that hangs for more than
  150 seconds and a screen that crashes (a boundary keeps the top bar working and offers a reload) are all handled, and an **offline banner** appears when the browser loses its connection. Unknown addresses show a "page not found" screen.
- **Keyboard and screen readers.** A "Skip to content" link is the first Tab stop. After you use the menu, focus moves to the new page and the tab title changes. Every control has a visible focus ring and a name, decision buttons are
  real toggle buttons (`aria-pressed`), saves are announced politely, and the role switcher marks the current role with `aria-current` and text, not colour. Tested with axe (WCAG 2.2 AA) and a keyboard-only sweep of every screen.

## 5-minute demo script

**Before you start** (30 seconds): run `npm run dev`; if you want a clean slate, stop it, run `npm run seed`, and start it again (this clears saved decisions and saved AI answers).
With a Gemini key in `.env` the AI parts are live; without one they show clearly labelled samples, and the demo works the same. Open http://localhost:5173 in a normal window; a phone-width window works too.

| Time | Do this | Say this |
| --- | --- | --- |
| **0:00** | Show **Home**. Point at the **Demo role** switcher in the top bar. | "Glow Lab turns consumer voice into formulation-ready insight. Three roles, one switcher. Everything you will see is fictional mock data." |
| **0:30** | **Consumer** → pick **GL-C0015** → **Start** the first study → answer one or two questions (try the microphone on a text question) → **Finish**. | "Mobile-first, one question per screen, voice answers, and a skin diary with photo consent. Consumers are pseudonyms, no names." |
| **1:15** | Switch to **Insights** (the switcher). On the **Dashboard**, click **Aqua Cushion Cream** in the study tabs, then the **Oily** chip. Open **Table view** on a chart. Click **Export CSV**. | "The answer arrives live, within 10 seconds. Filters re-slice everything. Findings flag who rates differently. Any insight is within three clicks, and every chart has a table and a CSV export." |
| **2:15** | Open **New study** and show the template cards and drag a question (do not publish). | "Study Builder: three templates, drag or keyboard reordering, publish to an audience." |
| **2:45** | Click **Glow AI** in the Insights menu. On **Themes** show the quotes. Open **Ask Glow** and click *"Why did the serum underperform with oily skin?"* | "Every AI output says 'AI-generated, review before use' and shows its evidence. Watch what happens with this question: the data says the serum does not underperform with oily skin (4.3 vs 4.2 stars). Ask Glow corrects the premise and points to the real weak spot, the cream with oily-skin reviewers at 2.8 stars. Answers are grounded only in the database and cite sources." |
| **3:30** | Switch to **Scientist**. On the **Insight board** click **Create Insight Brief** under *Aqua Cushion Cream*. Scroll the four sections. | "One click, one page: needs, evidence, recommended tweaks, risks. The numbers and the confidence score are computed in code; Gemini only explains. Risks include who could lose out and what the data cannot see." |
| **4:15** | In section 3 press **Tested** on the first tweak (add a note if time allows), then **Download PDF**. Open the PDF. | "Decisions are saved to the database with history. The PDF is the same brief, labelled, ready for a meeting." |
| **4:45** | Click **Insight board** in the menu: the filter chips now show *Tested 1*. | "Everyone sees what has been tested, adopted or rejected. Next steps: staff sign-in, real consumer data under a privacy review, and a paid AI tier." |

**If something goes wrong:** no key or Gemini busy: the screens fall back to saved answers and then to labelled samples, so keep going. A red message always has a **Try again** button.
Wrong state in the middle of a demo: stop, `npm run seed`, restart. Phone check: resize the window to about 390 px wide; nothing scrolls sideways.

## Privacy and limitations

Full detail, with how it was checked, is in **[REVIEW.md](REVIEW.md)**. The short version:

- **No real personal data.** Consumers are pseudonymous codes (`GL-C0001`…) with city-level location; there is no field for a name, email, phone, address or date of birth. Everything is generated.
- **Photos stay local.** Only with a ticked consent box, re-encoded on the server (GPS and camera details removed), stored under a random name in `backend/data/uploads`, deleted when consent is withdrawn, and never sent to Gemini or shown to the Insights or Scientist roles.
- **Free text is cleaned before the AI or a screen sees it:** emails, phone numbers, links and @handles are replaced with `[email removed]` and so on. Names cannot be detected reliably, so the text boxes ask people not to type them.
- **Bias check.** Every Insight Brief screens the evidence by skin-tone band (Light I-II, Medium III-IV, Deep V-VI) and flags where the pooled numbers hide a difference (an under-represented band, a rating gap, a tweak that points opposite ways, a complaint concentrated in one band). In the mock data it finds, for example, that "white cast" is in 36% of deep-tone sunscreen reviews against a pooled 14%.
  The AI also reads a sample balanced by star rating and skin tone. This is a screening aid, not a fairness certification: Fitzpatrick type is a rough proxy, bands are small, and the vocabulary has only 22 English words. A **"What this analysis can and can't tell you"** note is under Glow AI and in every brief.
- **Prototype-only access.** There is no real sign-in: anyone who knows a consumer code can open that diary, and the Insights, AI and Scientist APIs are open. Do not expose the app beyond your own machine with real data.

## Design system

Visual language comes from `reference.png`: warm peach/nude background, creamy white swatches,
glassy serum droplets and small gold flecks.

- **Tokens:** `frontend/src/styles/tokens.css` (CSS variables). Colours marked *sampled* were
  measured from the image; *derived* ones are lightened/darkened so text passes contrast.
  Tailwind reads these variables, so `bg-peach-500`, `text-ink`, `text-gold-text` etc. always match.
- **Type:** Cormorant Garamond (headlines) and Inter (body and data), bundled locally so they
  work offline.
- **Components** (`frontend/src/components/ui/`, import from `components/ui`): `Button`, `Card`,
  `Slider`, `EmojiRating`, `ProgressBar`, `Modal`, `DropletLoader`, plus the decorative `Backdrop`.
- **Accessibility:** WCAG AA contrast, visible focus rings, keyboard support, 44px+ touch
  targets, and `prefers-reduced-motion` respected. After changing any colour token, run
  `python scripts/contrast.py` (it checks every text/UI pairing and fails if one drops below AA).
  The `/design` page also shows the live contrast ratios.

### Previewing mobile layouts

The app is only reachable from this PC (not your network). To check mobile layouts, open it
in your browser and use the device toolbar (F12, then Ctrl+Shift+M). Opening it on a real
phone over Wi-Fi isn't wired up yet; it can be added when you want it.

## Deploy (free): Render

Glow Lab ships as **one Docker service**: FastAPI serves both the API and the built React app,
so there is one URL and no CORS setup. Target host is Render's free tier.

1. Push this folder to a GitHub repository.
2. On [render.com](https://render.com): **New → Blueprint**, pick the repo. It reads `render.yaml`
   and builds the `Dockerfile`.
3. When the build finishes, open the `onrender.com` URL Render gives you.

Things to know about the free tier:
- The service **sleeps after ~15 minutes idle**; the first visit afterwards takes about a minute.
- The disk is **wiped on every restart or deploy**, so the SQLite file starts empty each time.
  The app detects an empty database at startup and re-creates the mock data automatically
  (takes about a second). Anything entered in the live app is temporary.

Check the production build locally without Docker:

```
cd frontend && npm run build
cd ../backend && .venv\Scripts\python -m uvicorn app.main:app --port 8100
```

Then open http://localhost:8100. (If `frontend/dist` exists, FastAPI serves it automatically.)

## Data layer (mock data only)

Everything in the database is **fictional**: no real people, names, emails, phone numbers or
exact locations. Consumers are pseudonymous codes (`GL-C0001`) with only the traits below.

| Table | What it holds |
| --- | --- |
| `consumers` (300) | age band, skin type, skin tone (Fitzpatrick 1 to 6), country, city, climate |
| `consumer_concerns` | 1 to 3 skin concerns per consumer (dark spots, dryness, ...) |
| `products` (3) | Radiance C Serum, Aqua Cushion Cream, Daily Shield SPF 50 Fluid, each with viscosity, oil/water ratio, fragrance level and pH |
| `reviews` (1,500) | rating, title, comment, weeks of use, source (review/diary), would repurchase, date |
| `review_descriptors` | which vocabulary terms each review used (lightweight, sticky, dewy, greasy, ...) |
| `beauty_vocabulary` (22) | the shared word list, with definition and typical valence |
| `vocabulary_formula_map` | which formula property drives each word, in which direction, and how strongly |
| `studies` (3), `study_questions`, `participations`, `answers`, `diary_entries` | the Consumer experience (see above) |

About 60% of consumers are in India (15 cities), the rest across 15 other countries.

**The patterns are generated, not hand-written.** Each review's rating and wording come from how well
the product's formula suits that consumer: oily skin and humidity push towards "heavy" and "greasy" on
the rich cream (and lower ratings), sensitive skin feels the low-pH serum tingle, deeper skin tones
report a white cast on the sunscreen, and so on. Tune the weights in
`backend/app/seed/reference.py` and `generate.py`.

**See it working:** open http://localhost:8000/api/summary (or `/docs`). It returns counts,
distributions, per-product results, and five **pattern checks** that each pass or fail, plus integrity
checks (no orphaned rows, foreign keys valid).

```
npm run seed        rebuild all mock data (same data every time: fixed random seed 2026)
npm run seed -- --seed 7     a different random dataset
```

The database file is `backend/data/glowlab.db` (git-ignored). The app also seeds itself on startup
if the database is empty. It also **upgrades older databases in place** at startup (adds any new columns),
so you only need `npm run seed` if you want fresh mock data. Seeding includes about 300 completed and 40
in-progress past responses to the three studies, so the dashboard has data on day one; four demo consumers
are left untouched so the Consumer experience still has studies waiting.

## Folder structure

```
Loreal paris/
├── package.json            Root: `npm run dev` entry point
├── Dockerfile / render.yaml / .dockerignore   Free-tier Render deployment
├── scripts/
│   ├── dev.mjs             Sets up deps and starts both servers
│   ├── seed.mjs            `npm run seed`: rebuild the mock data
│   └── contrast.py         WCAG AA check for the colour tokens
├── backend/                FastAPI + SQLite
│   ├── requirements.txt
│   ├── data/               glowlab.db is created here (git-ignored)
│   └── app/
│       ├── main.py         App entry, CORS, router registration
│       ├── db.py           SQLite engine, session, Base class, in-place schema upgrade
│       ├── question_bank.py  Question building blocks and the 3 study templates
│       ├── regions.py      Region, skin-tone and age groupings shared by filters and audiences
│       ├── config.py       .env reader and settings (Gemini key never hardcoded)
│       ├── ai/             Glow AI: gemini.py (the only file that calls Google), corpus, themes, formula, ask, common, brief (Insight Brief), fairness (skin-tone check)
│       ├── routers/        API endpoints: health, summary, consumer, insights, ai, scientist
│       ├── models/         SQLAlchemy tables: consumer, product, review, vocabulary, study, diary, meta, ai (saved AI answers), scientist (insight decisions)
│       ├── schemas/        Pydantic request/response shapes (summary, consumer, insights)
│       ├── services/       Business logic: summary, consumer, builder (templates, publish), insights (dashboard, CSV), scientist (insight board, decisions), brief_pdf (PDF export)
│       └── seed/           Mock-data generator: reference.py, generate.py, studies.py, responses.py
└── frontend/               React + Vite + Tailwind
    ├── index.html
    ├── vite.config.js      Proxies /api to the back end
    ├── tailwind.config.js  Maps Tailwind colours to the CSS tokens
    └── src/
        ├── main.jsx
        ├── App.jsx         Routes (all inside the app shell)
        ├── styles/         tokens.css (design tokens)
        ├── pages/          Home, Design, consumer/ (home, test flow, diary, picker), insights/ (dashboard, studies, builder), ai/ (themes, formula ideas, Ask Glow), scientist/ (board, brief), NotFound
        ├── components/ui/  Design-system components
        ├── components/charts/  HBars, AreaLine, StackedBar, Heatmap, StatTile, ChartCard (frame + table view), tooltip hook
        ├── components/insights/  Filters, study tabs, findings, question editor (sortable), audience dialog
        ├── components/consumer/  Question inputs, voice text box, thank-you screen, demo session
        ├── components/layout/  AppShell: top bar, role switcher, role menu, offline banner, focus and title on navigation
        ├── components/scientist/  Decision buttons (Tested / Adopted / Rejected)
        ├── components/ai/  AI label, evidence panel, quotes, confidence meter, limitations note
        ├── hooks/          useSpeechToText, useLoad (loading / error / retry)
        └── lib/            roles.js (roles and menus), api.js (fetch wrapper, downloads), contrast.js
```

## Troubleshooting

- **Port already in use:** 5173 (app) and 8000 (API) must be free.
- **`http://127.0.0.1:5173` doesn't open:** use **http://localhost:5173**. The dev server listens on `localhost` only, on purpose, so nobody else on your network can reach an app that has no sign-in.
- **Python not found:** install Python 3.10+ and tick "Add to PATH".
- **AI says "Sample mode" though I added a key:** the `.env` file is read at start-up, so restart `npm run dev`. The file must be named exactly `.env` (not `.env.txt`) and sit next to `package.json`.
- **"Gemini rejected the API key":** re-copy the key from AI Studio; no quotes or spaces needed.
- **"free-tier limit was reached":** wait a minute (or until tomorrow for the daily limit); saved answers keep working.
- **PDF button says it can't build the brief or the server errors on `/pdf`:** the PDF library (`fpdf2`) installs on the next `npm run dev` after you update the code; if it did not, run `backend/.venv/Scripts/python -m pip install -r backend/requirements.txt`.
- **A decision or brief looks wrong after testing:** run `npm run seed` to reset everything to the clean mock data.
- **Reset the database:** stop the app and delete `backend/data/glowlab.db`.
- **Reinstall everything:** delete `backend/.venv` and `frontend/node_modules`, then `npm run dev`.
