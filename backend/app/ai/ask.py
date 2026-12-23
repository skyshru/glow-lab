"""Ask-Glow: answers grounded ONLY in the database, with sources.

How it stays grounded
  1. We work out what the question is about (product, consumer group, beauty words) and pull the facts from the database
     ourselves: formula attributes, ratings, word statistics, vocabulary links, study results and real comments.
  2. Every fact block gets a number: [S1], [S2]... Only those blocks are given to Gemini.
  3. Gemini must answer from them and cite them. We then drop any citation that is not a real block, show only the
     cited blocks as sources, flag figures that appear in no block, and refuse to present an answer that cites nothing.
"""

import re
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Product, Study, VocabularyFormulaLink, VocabularyTerm
from ..regions import AGE_BANDS, REGION_GROUPS, SKIN_TYPES, TONE_BANDS
from ..services import insights
from .common import INJECTION_RULE, clip, run, unmatched_numbers
from .corpus import load_comments, quote

MAX_QUESTION = 400
NO_ANSWER = "I can't answer that from the Glow Lab data."

SYSTEM = (
    "You are Ask-Glow, an assistant for a cosmetics consumer-insights team. You answer ONLY from the numbered sources in the "
    "user's message, which come from the team's database. If the sources do not contain the answer, say you cannot answer from the "
    "data and set answerable to false: never use outside knowledge, never guess. Cite the source number in square brackets, "
    "like [S3], after each claim. Quote figures exactly as they appear in the sources. These are associations in survey and review "
    "data: say 'is associated with', never that something 'caused' a result. If the question assumes something the sources do not support "
    "(for example that a product did badly with a group when the numbers show it did not), say so plainly first, then point to what the sources do show. " + INJECTION_RULE + " Reply with JSON only."
)

NEGATIVE = re.compile(r"\b(why|under.?perform\w*|worse|worst|lower|low|poor|dislike\w*|bad|complain\w*|problem\w*|issue\w*|drop\w*|fail\w*|hate\w*|unhappy)\b", re.I)
POSITIVE = re.compile(r"\b(best|better|higher|love\w*|like\w*|happy|praise\w*|strength\w*|good|great|succeed\w*|outperform\w*)\b", re.I)
STOP = set("the a an and or of to in on for with is are was were be do does did why what which who how when where about from that this it its "
           "they them their people consumers consumer users user skin product products reviews review study studies rate rated rating "
           "ratings than more most less very much many have has had not but can could would should tell show give me our us".split())

PRODUCT_WORDS = {  # words that point at a product, by category
    "serum": ["serum", "vitamin c", "radiance"], "cream": ["cream", "moisturi[sz]er", "aqua", "cushion"],
    "sunscreen": ["sunscreen", "sun screen", "spf", "sunblock", "sun block", "shield", "daily shield"],
}
SEGMENT_WORDS = [  # (regex, dimension, value)
    *[(rf"\b{s}\b", "skin_type", s) for s in SKIN_TYPES],
    *[(rf"(?<!\d){re.escape(a)}", "age", a) for a in AGE_BANDS],
    (r"\b(deep|dark|brown)\b(?: skin| tone| skin tone)", "tone", "deep"), (r"\b(light|fair|pale)\b(?: skin| tone| skin tone)", "tone", "light"),
    (r"\bmedium(?: skin| tone| skin tone)", "tone", "medium"),
    (r"\bnorth india|delhi|chandigarh|lucknow|jaipur\b", "region", "india-north"), (r"\bsouth india|bengaluru|bangalore|chennai|hyderabad|kochi\b", "region", "india-south"),
    (r"\bwest india|mumbai|pune|ahmedabad|bhopal\b", "region", "india-west"), (r"\beast india|kolkata|guwahati|patna\b", "region", "india-east"),
    (r"\bmiddle east|dubai|riyadh|gulf\b", "region", "middle-east"), (r"\beurope|london|paris|berlin|uk\b", "region", "europe"),
    (r"\bamericas?|usa|\bus\b|new york|houston|toronto|brazil|mexico\b", "region", "americas"), (r"\basia|tokyo|seoul|jakarta|sydney|japan|korea\b", "region", "asia-pacific"),
    (r"\bafrica|lagos|johannesburg|nigeria\b", "region", "africa"),
]
DIM_LABEL = {"skin_type": lambda v: f"{v}-skin", "age": lambda v: f"aged {v}", "tone": lambda v: f"{TONE_BANDS[v][0]} skin tone",
             "region": lambda v: f"in {REGION_GROUPS[v][0]}"}


# "Which product do dry-skin people like least?" compares products, so it must not quietly keep the product from the last question.
CROSS_PRODUCT = re.compile(r"\b(which|what)\s+(\w+\s+)?(product|products|one|ones)\b|\b(any|every|each|all|other)\s+(of\s+the\s+)?products?\b|\bcompar(e|ed|ing|ison)\b|\b(across|between|among)\s+(the\s+)?products\b|\b(best|worst|top|bottom)\s+(rated\s+)?products?\b")


def _detect(question: str, products: list[Product], terms: list[str]):
    q = question.lower()
    prods = []
    for p in products:
        words = PRODUCT_WORDS[p.category] + [re.escape(w) for w in re.findall(r"[a-z]{4,}", p.name.lower())]
        if any(re.search(rf"\b{w}\b", q) for w in words):
            prods.append(p)
    segs: dict[str, set] = defaultdict(set)
    for rx, dim, val in SEGMENT_WORDS:
        if re.search(rx, q):
            segs[dim].add(val)
    if re.search(r"\bindia(n)?\b", q) and "region" not in segs:
        segs["region"] |= {"india-north", "india-south", "india-west", "india-east"}
    words = [t for t in terms if re.search(rf"\b{re.escape(t)}\b", q)]
    return prods, dict(segs), words


def _in_seg(item: dict, segs: dict) -> bool:
    return all(item["seg"][d] in vals for d, vals in segs.items())


def _seg_label(segs: dict) -> str:
    if not segs:
        return "all reviewers"
    parts = []
    for d, vals in segs.items():
        parts.append(" or ".join(DIM_LABEL[d](v) for v in sorted(vals)))
    return ", ".join(parts) + " reviewers"


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _f1(x):
    return "n/a" if x is None else f"{x:.1f}"


class Pack:
    """The numbered fact blocks for one question."""

    def __init__(self):
        self.sources: list[dict] = []

    def add(self, type_: str, title: str, lines: list[str], **extra) -> str:
        sid = f"S{len(self.sources) + 1}"
        self.sources.append(dict(id=sid, type=type_, title=title, lines=lines, **extra))
        return sid

    def text(self) -> str:
        blocks = []
        for s in self.sources:
            body = "\n".join(s["lines"])
            blocks.append(f"[{s['id']}] {s['title']}\n{body}")
        return "\n\n".join(blocks)


def build_pack(db: Session, question: str, prior_question: str | None = None) -> tuple[Pack, dict]:
    """Collect the facts. Returns the pack plus what we understood about the question (shown to the user)."""
    products = list(db.scalars(select(Product).order_by(Product.id)))
    vocab = {t.term: t for t in db.scalars(select(VocabularyTerm))}
    prods, segs, words = _detect(question, products, list(vocab))
    if not prods and prior_question and (segs or words) and not CROSS_PRODUCT.search(question.lower()):  # a follow-up like "and for dry skin?" keeps the earlier product
        p2, _, _ = _detect(prior_question, products, list(vocab))
        prods = p2
    reviews = [c for c in load_comments(db) if c["kind"] in ("review", "diary_review")]
    pack = Pack()

    # 1. what the products are
    shown = prods or products
    pack.add("formula", "Products and their formula attributes", [
        f"{p.name} ({p.category}): viscosity {p.viscosity_mpas:,.0f} mPa·s, oil phase {p.oil_water_ratio * 100:.0f}%, "
        f"fragrance {p.fragrance_level:g} out of 10, pH {p.ph:g}" for p in shown])

    # 2. the overall picture
    lines = []
    for p in products:
        mine = [r for r in reviews if r["product_id"] == p.id]
        rep = _avg([1.0 if r["repurchase"] else 0.0 for r in mine])
        lines.append(f"{p.name}: average rating {_f1(_avg([r['rating'] for r in mine]))} from {len(mine)} reviews; "
                     f"{'n/a' if rep is None else f'{rep * 100:.0f}%'} would repurchase")
    pack.add("reviews", "Average review rating by product", lines)
    lines = []
    for p in products:
        cells = []
        for st in SKIN_TYPES:
            xs = [r["rating"] for r in reviews if r["product_id"] == p.id and r["skin_type"] == st]
            cells.append(f"{st} {_f1(_avg(xs))} (n={len(xs)})")
        lines.append(f"{p.name}: " + "; ".join(cells))
    pack.add("reviews", "Average review rating by product and skin type", lines)
    combos = []
    for p in products:
        for st in SKIN_TYPES:
            xs = [r["rating"] for r in reviews if r["product_id"] == p.id and r["skin_type"] == st]
            if len(xs) >= 20:
                combos.append((_avg(xs), p.name, st, len(xs)))
    combos.sort()
    if combos:
        fmt = lambda c: f"{c[1]} with {c[2]}-skin reviewers: {c[0]:.1f} stars (n={c[3]})"
        pack.add("reviews", "Lowest and highest rated product and skin-type pairs (at least 20 reviews each)",
                 ["Lowest: " + "; ".join(fmt(c) for c in combos[:3]), "Highest: " + "; ".join(fmt(c) for c in combos[::-1][:3])])

    # 3. focus: the product(s) and group the question is about
    focus = prods[:2]
    for p in focus:
        pool = [r for r in reviews if r["product_id"] == p.id]
        inside = [r for r in pool if _in_seg(r, segs)] if segs else pool
        outside = [r for r in pool if r not in inside] if segs else []
        who = _seg_label(segs)
        if segs and len(inside) >= 3:
            ai, ao = _avg([r["rating"] for r in inside]), _avg([r["rating"] for r in outside])
            ri, ro = _avg([1.0 if r["repurchase"] else 0.0 for r in inside]), _avg([1.0 if r["repurchase"] else 0.0 for r in outside])
            gap = f"; gap {ai - ao:+.1f} stars" if ai is not None and ao is not None else ""
            pack.add("reviews", f"{p.name}: {who} vs everyone else", [
                f"{who}: average rating {_f1(ai)} from {len(inside)} reviews; {'n/a' if ri is None else f'{ri * 100:.0f}%'} would repurchase",
                f"Everyone else: average rating {_f1(ao)} from {len(outside)} reviews; {'n/a' if ro is None else f'{ro * 100:.0f}%'} would repurchase" + gap])
        # words: what this group says compared with everyone else, ranked by how much the word moves ratings
        rows = []
        for term in vocab:
            wi = [r for r in inside if term in r["terms"]]
            if len(wi) < 4:
                continue
            wo = [r for r in outside if term in r["terms"]]
            a_with, a_without = _avg([r["rating"] for r in wi]), _avg([r["rating"] for r in inside if term not in r["terms"]])
            gap_w = (a_with - a_without) if a_without is not None else 0.0
            rows.append((abs(gap_w) * len(wi) / len(inside), term, len(wi) / len(inside), (len(wo) / len(outside)) if outside else None, a_with, a_without))
        rows.sort(reverse=True)
        hot = [r for r in rows[:7]]
        if hot:
            lines = []
            for _, term, prev, prev_out, a_with, a_without in hot:
                vs = f" vs {prev_out * 100:.0f}% of everyone else" if prev_out is not None else ""
                lines.append(f"“{term}”: used by {prev * 100:.0f}% of {who}{vs}; reviews using it average {_f1(a_with)} stars, "
                             f"without it {_f1(a_without)}")
            pack.add("words", f"{p.name}: words used by {who}", lines)
            ids = {t for _, t, *_ in hot}
            link_lines = []
            for term, prop, d, w in db.execute(select(VocabularyTerm.term, VocabularyFormulaLink.property, VocabularyFormulaLink.direction,
                                                       VocabularyFormulaLink.weight).join(VocabularyFormulaLink, VocabularyFormulaLink.term_id == VocabularyTerm.id)
                                               .where(VocabularyTerm.term.in_(ids))):
                link_lines.append(f"“{term}” rises when {prop.replace('_', ' ')} goes {'up' if d > 0 else 'down'} (link strength {w:g} out of 1)")
            unlinked = [t for t in ids if t not in {l.split("”")[0].lstrip("“") for l in link_lines}]
            link_lines += [f"“{t}” has no link to any formula property in the vocabulary" for t in sorted(unlinked)]
            pack.add("vocabulary", "Beauty vocabulary: which formula property drives each word", sorted(link_lines))

    # 4. study results for the same product / group
    filters = {d: sorted(v) for d, v in segs.items()}
    stud_lines = []
    for st in db.scalars(select(Study).where(Study.status != "draft").order_by(Study.id)):
        if focus and st.kind == "survey" and st.product_id not in {p.id for p in focus}:
            continue
        everyone = insights.dashboard(db, st.id, {})["kpis"]
        if not everyone["rating_n"]:
            continue
        label = f"{st.title}"
        line = f"{label}: average rating {_f1(everyone['avg_rating'])} from {everyone['rating_n']} people"
        if segs:
            mine = insights.dashboard(db, st.id, filters)["kpis"]
            line += f"; among {_seg_label(segs)}: {_f1(mine['avg_rating'])} from {mine['rating_n']} people"
        stud_lines.append(line)
    if stud_lines:
        pack.add("study", "Study results (headline rating)", stud_lines[:6])

    # 5. real comments: relevant to the product and group, matched to the question's words
    pool = [c for c in load_comments(db) if (not focus or c["product_id"] in {p.id for p in focus} or c["product_id"] is None) and _in_seg(c, segs)]
    keys = {w for w in re.findall(r"[a-z]{4,}", question.lower()) if w not in STOP} | set(words)
    prefer = -1 if NEGATIVE.search(question) else 1 if POSITIVE.search(question) else 0

    def score(c):
        hits = sum(1 for k in keys if k in c["text"].lower() or k in c["terms"])
        tone = 0 if not prefer or c["rating"] is None else (1 if (c["rating"] <= 2 if prefer < 0 else c["rating"] >= 4) else 0)
        return (-(hits * 2 + tone), c["ref"])

    def hits(c):
        return sum(1 for k in keys if k in c["text"].lower() or k in c["terms"])

    # With no product or group to anchor on, only comments that actually match the question's words are relevant.
    relevant = pool if (focus or segs) else [c for c in pool if hits(c) > 0]
    if relevant:
        for c in sorted(relevant, key=score)[:6]:
            q = quote(c)
            pack.add("comment", f"{q['source']} {c['ref']}" + (f" ({c['product']})" if c["product"] else ""), [f"“{clip(c['text'], 260)}”",
                     f"Rated {q['rating']}/5 · {q['who']}" if q["rating"] else q["who"]], quote=q)
    understood = dict(products=[p.name for p in prods], group=_seg_label(segs) if segs else None, words=words)
    return pack, understood


# --------------------------------------------------------------------------- answering
def _parse_for(pack: Pack):
    valid = {s["id"] for s in pack.sources}
    facts = pack.text()

    def parse(raw) -> dict:
        if not isinstance(raw, dict) or "answer" not in raw:
            raise ValueError("no answer field")
        answer = clip(raw.get("answer"), 1400)
        answerable = raw.get("answerable") is not False
        cited_in_text = set(re.findall(r"\bS\d+\b", answer))
        cited = [s for s in dict.fromkeys(list(raw.get("cited") or []) + sorted(cited_in_text, key=lambda x: int(x[1:]))) if s in valid]
        for bogus in cited_in_text - valid:  # a citation to a source that does not exist is removed from the text
            answer = re.sub(rf"\s*\[{bogus}\]", "", answer)
        if not answerable or not cited:
            return dict(answerable=False, answer=NO_ANSWER if answerable is False or not answer else
                        f"{NO_ANSWER} (The model's reply cited no source from the database, so it is not shown.)", cited=[], unmatched=[],
                        caveats="")
        return dict(answerable=True, answer=answer, cited=cited, caveats=clip(raw.get("caveats"), 240),
                    unmatched=unmatched_numbers(answer, facts))

    return parse


def _prompt(pack: Pack, question: str, history: list[dict]) -> str:
    convo = "\n".join(f"{'Team member' if h['role'] == 'user' else 'Ask-Glow'}: {clip(h['text'], 400)}" for h in history[-4:])
    return f"""Sources (the ONLY facts you may use):
<sources>
{pack.text()}
</sources>

{f'Earlier in this conversation (context only, NOT a source):{chr(10)}<conversation>{chr(10)}{convo}{chr(10)}</conversation>' if convo else ''}

Question: <question>{clip(question, MAX_QUESTION)}</question>

Answer in at most 120 words of plain language for a non-statistician, citing sources like [S3]. Lead with the answer.
Return exactly: {{"answerable": true, "answer": "", "cited": ["S1"], "caveats": ""}}
"caveats" is one optional sentence about what the data cannot tell (for example small groups or association vs cause)."""


def _sample_answer(pack: Pack, understood: dict, question: str) -> dict:
    """No AI available: assemble an answer from the same facts, by template."""
    by_title = {s["title"]: s for s in pack.sources}
    focus = next((s for s in pack.sources if " vs everyone else" in s["title"]), None)
    words = next((s for s in pack.sources if s["type"] == "words"), None)
    vocab = next((s for s in pack.sources if s["type"] == "vocabulary"), None)
    extremes = next((s for s in pack.sources if s["title"].startswith("Lowest and highest")), None)
    quote_src = next((s for s in pack.sources if s["type"] == "comment"), None)
    caveat = "Sample answer assembled from the database by a fixed template, not by AI. It describes associations, not causes."
    understood_anything = bool(understood["products"] or understood["group"] or understood["words"] or quote_src)
    overview = re.search(r"\b(overall|best|worst|compare|comparison|which|all products|summary|rating|ratings|rated|lowest|highest)\b", question, re.I)
    if not understood_anything and not overview:
        return dict(answerable=False, answer=f"{NO_ANSWER} Try naming a product (serum, cream or sunscreen), a skin type, or a word consumers use.",
                    cited=[], unmatched=[], caveats="")
    cites, parts = [], []
    if focus:
        inside, rest = focus["lines"][0], focus["lines"][1]
        gap = re.search(r"gap ([+-][\d.]+) stars", rest)
        if NEGATIVE.search(question) and gap and float(gap.group(1)) >= 0 and extremes:
            parts.append(f"The data does not show that. {inside}. {rest}. [{focus['id']}]")
            parts.append(f"The weakest pairings in the data are different: {extremes['lines'][0].removeprefix('Lowest: ')}. [{extremes['id']}]")
            cites += [focus["id"], extremes["id"]]
        else:
            parts.append(f"{inside}. {rest}. [{focus['id']}]")
            cites.append(focus["id"])
    elif extremes and overview:
        parts.append(f"{extremes['lines'][0]}. {extremes['lines'][1]}. [{extremes['id']}]")
        cites.append(extremes["id"])
    if words:
        parts.append(f"Words that move ratings most there: {'; '.join(words['lines'][:2])}. [{words['id']}]")
        cites.append(words["id"])
    if vocab and vocab["lines"]:
        parts.append(f"In the vocabulary, {vocab['lines'][0]}. [{vocab['id']}]")
        cites.append(vocab["id"])
    if quote_src:
        parts.append(f"One real comment: {quote_src['lines'][0]} [{quote_src['id']}]")
        cites.append(quote_src["id"])
    if not parts:
        overall = by_title["Average review rating by product"]
        parts, cites = ["Overall picture: " + "; ".join(overall["lines"]) + f". [{overall['id']}]"], [overall["id"]]
    return dict(answerable=True, answer=" ".join(parts), cited=list(dict.fromkeys(cites)), unmatched=[], caveats=caveat)


def ask(db: Session, question: str, history: list[dict], refresh: bool = False) -> dict:
    question = clip(question, MAX_QUESTION)
    prior = next((h["text"] for h in reversed(history) if h["role"] == "user"), None)
    pack, understood = build_pack(db, question, prior)
    result = run(db, "ask", SYSTEM, _prompt(pack, question, history), _parse_for(pack), lambda: _sample_answer(pack, understood, question),
                 refresh=refresh, max_tokens=2048)
    cited = set(result.get("cited") or [])
    sources = [s for s in pack.sources if s["id"] in cited]
    return {**result, "question": question, "sources": sources, "considered": len(pack.sources), "understood": understood}
