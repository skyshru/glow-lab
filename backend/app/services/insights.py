"""Insights dashboard analytics and CSV export. All numbers come from one filtered slice, so every chart agrees."""

import csv
import datetime as dt
import io
import math
import re
from collections import Counter, defaultdict

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import utcnow
from ..models import Answer, Consumer, Participation, Product, Study, StudyQuestion
from ..regions import AGE_BANDS, REGION_GROUPS, REGION_OF_CITY, SKIN_TYPES, TONE_BANDS, TONE_OF_FITZ

DIMS = ("skin_type", "tone", "age", "region")
DIM_TITLES = {"skin_type": "Skin type", "tone": "Skin tone", "age": "Age", "region": "Region"}
MIN_GROUP = 10  # smallest group we will compare in a finding
MIN_GAP = 0.5  # smallest star gap worth reporting
INTENT_ORDER = ["definitely", "probably", "not_sure", "probably_not", "no"]
INTENT_LABELS = dict(definitely="Definitely", probably="Probably", not_sure="Not sure", probably_not="Probably not", no="No")


def dim_options(dim: str) -> list[tuple[str, str]]:
    if dim == "skin_type":
        return [(t, t.capitalize()) for t in SKIN_TYPES]
    if dim == "tone":
        return [(k, v[0]) for k, v in TONE_BANDS.items()]
    if dim == "age":
        return [(a, a) for a in AGE_BANDS]
    return [(k, v[0]) for k, v in REGION_GROUPS.items()]


def seg_of(c: Consumer) -> dict:
    return dict(skin_type=c.skin_type, tone=TONE_OF_FITZ[c.fitzpatrick], age=c.age_band, region=REGION_OF_CITY.get(c.region, "other"))


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def _r(x, nd=2):
    return None if x is None else round(x, nd)


def clean_filters(raw: dict) -> dict:
    """Keep only known values, so odd URLs can't break anything."""
    ok = {d: {v for v, _ in dim_options(d)} for d in DIMS}
    return {d: [v for v in dict.fromkeys(raw.get(d) or []) if v in ok[d]] for d in DIMS}


def _passes(seg: dict, filters: dict, exclude: str | None = None) -> bool:
    return all(seg[d] in filters[d] for d in DIMS if filters[d] and d != exclude)


def study_label(study: Study, products: dict) -> str:
    return products.get(study.product_id) if study.kind == "survey" and study.product_id in products else study.title


# ----------------------------------------------------------------------------- loading
class Slice:
    """Everything the dashboard needs for one study (or all non-draft studies), loaded once."""

    def __init__(self, db: Session, study_id: int | None):
        self.products = {p.id: p.name for p in db.scalars(select(Product))}
        q = select(Study).where(Study.status != "draft").order_by(Study.id)
        self.all_studies = db.scalars(q).all()
        if study_id is not None and study_id not in {s.id for s in self.all_studies}:
            raise HTTPException(404, "Study not found")
        self.studies = [s for s in self.all_studies if study_id in (None, s.id)]
        ids = [s.id for s in self.studies]
        self.questions: dict[int, list[StudyQuestion]] = defaultdict(list)
        for sq in db.scalars(select(StudyQuestion).where(StudyQuestion.study_id.in_(ids)).order_by(StudyQuestion.study_id, StudyQuestion.position)):
            self.questions[sq.study_id].append(sq)
        self.qmap = {sq.id: sq for qs in self.questions.values() for sq in qs}

        self.parts = []
        for part, c in db.execute(select(Participation, Consumer).join(Consumer, Consumer.id == Participation.consumer_id)
                                  .where(Participation.study_id.in_(ids))):
            self.parts.append(dict(id=part.id, study_id=part.study_id, status=part.status, started=part.started_at,
                                   completed=part.completed_at, code=c.code, seg=seg_of(c), city=c.region, country=c.country,
                                   skin_tone=c.skin_tone, age=c.age_band, skin_type=c.skin_type))
        self.by_id = {p["id"]: p for p in self.parts}
        self.answers: dict[int, dict[int, Answer]] = defaultdict(dict)  # participation -> question -> answer
        for a in db.scalars(select(Answer).join(Participation, Participation.id == Answer.participation_id)
                            .where(Participation.study_id.in_(ids))):
            self.answers[a.participation_id][a.question_id] = a

        # Which question is the headline rating of each study (and which arm it belongs to)?
        self.overall: dict[int, str | None] = {}
        for sid, qs in self.questions.items():
            marked = [sq for sq in qs if sq.kind == "emoji" and (sq.config or {}).get("role") == "overall"]
            for sq in marked or [next((s for s in qs if s.kind == "emoji"), None)]:
                if sq is not None:
                    self.overall[sq.id] = sq.arm

    def label(self, study_id: int, arm: str | None = None) -> str:
        study = next(s for s in self.studies if s.id == study_id)
        base = study_label(study, self.products)
        return f"{base} ({arm})" if arm else base

    def observations(self) -> list[dict]:
        """One row per headline-rating answer."""
        out = []
        for pid, answers in self.answers.items():
            part = self.by_id[pid]
            for qid, arm in self.overall.items():
                a = answers.get(qid)
                if a is not None and a.number is not None:
                    out.append(dict(pid=pid, study_id=part["study_id"], arm=arm, rating=a.number, seg=part["seg"]))
        return out


# ----------------------------------------------------------------------------- dashboard
def dashboard(db: Session, study_id: int | None, filters: dict) -> dict:
    s = Slice(db, study_id)
    filters = clean_filters(filters)
    in_f = lambda p, ex=None: _passes(p["seg"], filters, ex)
    parts = [p for p in s.parts if in_f(p)]
    done = [p for p in parts if p["status"] == "completed"]
    started = [p for p in parts if p["status"] != "invited"]
    obs_all = s.observations()
    obs = [o for o in obs_all if _passes(o["seg"], filters)]

    # --- KPIs
    intent_vals = []
    for p in done:
        for qid, a in s.answers[p["id"]].items():
            if (s.qmap[qid].config or {}).get("role") == "intent" and a.choices:
                intent_vals.append(a.choices[0])
    kpis = dict(
        completed=len(done), started=len(started), invited=len(parts),
        response_rate=_r(len(done) / len(parts), 3) if parts else None,
        avg_rating=_r(_mean([o["rating"] for o in obs])), rating_n=len(obs),
        would_buy=_r(sum(v in ("definitely", "probably") for v in intent_vals) / len(intent_vals), 3) if intent_vals else None,
        intent_n=len(intent_vals),
        live_studies=sum(st.status == "live" for st in s.all_studies),
    )

    # --- responses over the last 28 days
    today = utcnow().date()
    per_day = Counter(p["completed"].date() for p in done if p["completed"])
    over_time = [dict(date=(today - dt.timedelta(days=i)).isoformat(), count=per_day.get(today - dt.timedelta(days=i), 0))
                 for i in range(27, -1, -1)]

    # --- ratings
    dist = Counter(int(o["rating"]) for o in obs)
    rating_distribution = [dict(value=v, count=dist.get(v, 0)) for v in range(1, 6)]

    # --- rating by each dimension (faceted: a dimension ignores its own filter so you can compare its groups)
    by_segment = {}
    for d in DIMS:
        rows = []
        pool = [o for o in obs_all if _passes(o["seg"], filters, d)]
        for value, label in dim_options(d):
            vals = [o["rating"] for o in pool if o["seg"][d] == value]
            rows.append(dict(value=value, label=label, n=len(vals), avg=_r(_mean(vals)), selected=value in filters[d]))
        by_segment[d] = rows

    # --- filter options with how many completed respondents each would show
    options = {}
    for d in DIMS:
        pool = [p for p in s.parts if p["status"] == "completed" and in_f(p, d)]
        counts = Counter(p["seg"][d] for p in pool)
        options[d] = [dict(value=v, label=lab, count=counts.get(v, 0)) for v, lab in dim_options(d)]

    # --- words and purchase intent
    words = Counter()
    for p in done:
        for qid, a in s.answers[p["id"]].items():
            if s.qmap[qid].kind == "multi" and a.choices:
                labels = {o["value"]: o["label"] for o in s.qmap[qid].config["options"]}
                words.update(labels.get(c, c) for c in a.choices)
    top_words = [dict(term=t, count=n, share=_r(n / len(done), 3)) for t, n in words.most_common(10)] if done else []
    ic = Counter(intent_vals)
    intent = [dict(value=v, label=INTENT_LABELS[v], count=ic.get(v, 0)) for v in INTENT_ORDER]

    # --- groups (study x arm) for scorecards, heat map and findings
    groups = []
    for st in s.studies:
        arms = sorted({o["arm"] for o in obs_all if o["study_id"] == st.id}, key=lambda a: (a is None, a or ""))
        for arm in arms or [None]:
            groups.append((st, arm))
    scorecards = []
    for st, arm in groups:
        mine = [o for o in obs if o["study_id"] == st.id and o["arm"] == arm]
        n_done = sum(p["study_id"] == st.id for p in done)
        scorecards.append(dict(study_id=st.id, arm=arm, label=s.label(st.id, arm), status=st.status, kind=st.kind, completed=n_done,
                               avg_rating=_r(_mean([o["rating"] for o in mine])), rating_n=len(mine)))
    heat_pool = [o for o in obs_all if _passes(o["seg"], filters, "skin_type")]
    heatmap = dict(
        columns=[dict(key=f"{st.id}:{arm or ''}", label=s.label(st.id, arm)) for st, arm in groups],
        rows=[dict(value=v, label=lab, cells=[
            (lambda vals: dict(avg=_r(_mean(vals)), n=len(vals)))([o["rating"] for o in heat_pool
                                                                   if o["seg"]["skin_type"] == v and o["study_id"] == st.id and o["arm"] == arm])
            for st, arm in groups]) for v, lab in dim_options("skin_type")],
    )

    result = dict(
        generated_at=utcnow().isoformat(timespec="seconds") + "Z", scope=dict(study_id=study_id, filters=filters),
        studies=[dict(id=st.id, title=st.title, kind=st.kind, status=st.status, label=study_label(st, s.products)) for st in s.all_studies],
        filter_options=options, kpis=kpis, responses_over_time=over_time, rating_distribution=rating_distribution,
        rating_by_segment=by_segment, top_words=top_words, intent=intent, scorecards=scorecards, heatmap=heatmap,
        findings=_findings(s, obs_all, filters, groups), comments=_comments(s, done, obs, 6),
        sensory=[], question_results=[],
    )
    if study_id is not None:
        result["sensory"] = _sensory(s, study_id, filters)
        result["question_results"] = _question_results(s, study_id, done)
    return result


def _segment_phrase(dim: str, value: str, label: str) -> str:
    return {"skin_type": f"{label}-skin consumers", "tone": f"{label} skin tones", "age": f"Consumers aged {label}",
            "region": f"Consumers in {label}"}[dim]


def _findings(s: Slice, obs_all: list[dict], filters: dict, groups) -> list[dict]:
    """Segments whose average rating differs from everyone else's by at least half a star (and have enough people)."""
    found = []
    for st, arm in groups:
        mine = [o for o in obs_all if o["study_id"] == st.id and o["arm"] == arm]
        for d in DIMS:
            pool = [o for o in mine if _passes(o["seg"], filters, d)]
            for value, label in dim_options(d):
                inside = [o["rating"] for o in pool if o["seg"][d] == value]
                outside = [o["rating"] for o in pool if o["seg"][d] != value]
                if len(inside) < MIN_GROUP or len(outside) < MIN_GROUP:
                    continue
                gap = _mean(inside) - _mean(outside)
                if abs(gap) < MIN_GAP:
                    continue
                subject = s.label(st.id, arm)
                found.append(dict(
                    dimension=d, dimension_title=DIM_TITLES[d], segment=value, segment_label=label, study_id=st.id, subject=subject,
                    direction="higher" if gap > 0 else "lower", gap=_r(abs(gap), 1), avg=_r(_mean(inside)), rest_avg=_r(_mean(outside)),
                    n=len(inside), n_rest=len(outside), score=abs(gap) * math.sqrt(len(inside)),
                    text=f"{_segment_phrase(d, value, label)} rate {subject} {abs(gap):.1f} stars {'higher' if gap > 0 else 'lower'} "
                         f"than everyone else ({_mean(inside):.1f} vs {_mean(outside):.1f}).",
                ))
    found.sort(key=lambda f: -f["score"])
    for f in found:
        del f["score"]
    return found[:5]


def _sensory(s: Slice, study_id: int, filters: dict) -> list[dict]:
    out = []
    mine = [p for p in s.parts if p["study_id"] == study_id and p["status"] != "invited"]
    for sq in s.questions[study_id]:
        if sq.kind != "slider":
            continue
        vals = lambda ps: [s.answers[p["id"]][sq.id].number for p in ps if sq.id in s.answers[p["id"]]]
        sel = vals([p for p in mine if _passes(p["seg"], filters)])
        allv = vals(mine)
        out.append(dict(question_id=sq.id, position=sq.position, prompt=sq.prompt, arm=sq.arm, min_label=sq.config.get("min_label", ""),
                        max_label=sq.config.get("max_label", ""), formula_property=sq.formula_property,
                        mean=_r(_mean(sel), 1), n=len(sel), all_mean=_r(_mean(allv), 1), all_n=len(allv)))
    return out


def _question_results(s: Slice, study_id: int, done: list[dict]) -> list[dict]:
    out = []
    ids = {p["id"] for p in done}
    for sq in s.questions[study_id]:
        ans = [a for pid in ids if (a := s.answers[pid].get(sq.id)) is not None]
        row = dict(id=sq.id, position=sq.position, kind=sq.kind, prompt=sq.prompt, arm=sq.arm, n=len(ans),
                   role=(sq.config or {}).get("role"))
        if sq.kind in ("emoji", "slider"):
            nums = [a.number for a in ans if a.number is not None]
            c = Counter(int(n) for n in nums)
            if sq.kind == "emoji":
                labels = {o["value"]: f'{o["emoji"]} {o["label"]}' for o in sq.config.get("options", [])}
                dist = [dict(value=v, label=labels.get(v, str(v)), count=c.get(v, 0)) for v in range(1, 6)]
            else:  # a 0-10 slider is easier to read in five bands than in eleven near-empty rows
                bands = [(0, 2), (3, 4), (5, 6), (7, 8), (9, 10)]
                dist = [dict(value=lo, label=f"{lo} to {hi}", count=sum(c.get(v, 0) for v in range(lo, hi + 1))) for lo, hi in bands]
            row.update(mean=_r(_mean(nums), 2), distribution=dist)
        elif sq.kind in ("single", "multi"):
            c = Counter(v for a in ans for v in (a.choices or []))
            row["options"] = [dict(value=o["value"], label=o["label"], count=c.get(o["value"], 0)) for o in sq.config["options"]]
        else:
            row["comments"] = [dict(text=a.text, via_voice=a.via_voice) for a in sorted(ans, key=lambda a: a.answered_at, reverse=True)[:5] if a.text]
        out.append(row)
    return out


def _comments(s: Slice, done: list[dict], obs: list[dict], limit: int) -> list[dict]:
    rating = {o["pid"]: o["rating"] for o in obs}
    rows = []
    for p in done:
        for qid, a in s.answers[p["id"]].items():
            if s.qmap[qid].kind == "text" and a.text:
                rows.append((a.answered_at, dict(text=a.text, via_voice=a.via_voice, code=p["code"], rating=rating.get(p["id"]),
                                                 who=f"{p['skin_type'].capitalize()} skin · {p['city']} · {p['age']}",
                                                 study=s.label(p["study_id"]))))
    return [r for _, r in sorted(rows, key=lambda x: x[0], reverse=True)[:limit]]


# ----------------------------------------------------------------------------- CSV export
_FORMULA_START = re.compile(r"^[=+\-@\t\r]")


def _cell(v):
    """Stop spreadsheet formula injection: a text answer starting with = + - @ would otherwise run in Excel."""
    if isinstance(v, str) and _FORMULA_START.match(v):
        return "'" + v
    return v


def _value_text(sq: StudyQuestion, a: Answer) -> str:
    if sq.kind in ("emoji", "slider"):
        return "" if a.number is None else (str(int(a.number)) if float(a.number).is_integer() else str(a.number))
    if sq.kind in ("single", "multi"):
        labels = {o["value"]: o["label"] for o in sq.config.get("options", [])}
        return "; ".join(labels.get(c, c) for c in (a.choices or []))
    return a.text or ""


def export_csv(db: Session, study_id: int | None, filters: dict, fmt: str) -> tuple[str, bytes]:
    if fmt not in ("wide", "long"):
        raise HTTPException(422, "format must be wide or long")
    if fmt == "wide" and study_id is None:
        raise HTTPException(422, "Pick a single study to export one row per respondent.")
    s = Slice(db, study_id)
    filters = clean_filters(filters)
    rows = sorted((p for p in s.parts if p["status"] != "invited" and _passes(p["seg"], filters)), key=lambda p: p["id"])
    tone = {v: lab for v, (lab, _) in TONE_BANDS.items()}
    region = {k: v[0] for k, v in REGION_GROUPS.items()}
    study_by_id = {st.id: st for st in s.studies}
    who = lambda p: [p["code"], p["age"], p["skin_type"], p["skin_tone"], tone[p["seg"]["tone"]], p["country"], p["city"], region.get(p["seg"]["region"], "")]
    who_cols = ["consumer_code", "age_band", "skin_type", "fitzpatrick_tone", "skin_tone_band", "country", "city", "region_group"]

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n")
    if fmt == "wide":
        qs = s.questions[study_id]
        w.writerow(["response_id", "study_id", "study_title", *who_cols, "status", "started_at", "completed_at"] +
                   [f"Q{q.position}: {q.prompt}" + (f" [{q.arm}]" if q.arm else "") for q in qs])
        for p in rows:
            ans = s.answers[p["id"]]
            w.writerow([_cell(v) for v in [p["id"], study_id, study_by_id[study_id].title, *who(p), p["status"],
                                           p["started"].isoformat() if p["started"] else "", p["completed"].isoformat() if p["completed"] else "",
                                           *[_value_text(q, ans[q.id]) if q.id in ans else "" for q in qs]]])
    else:
        w.writerow(["response_id", "study_id", "study_title", *who_cols, "status", "question_no", "question", "arm", "kind",
                    "formula_property", "answer_number", "answer_choices", "answer_text", "via_voice", "answered_at"])
        for p in rows:
            for qid, a in sorted(s.answers[p["id"]].items(), key=lambda kv: s.qmap[kv[0]].position):
                sq = s.qmap[qid]
                w.writerow([_cell(v) for v in [
                    p["id"], p["study_id"], study_by_id[p["study_id"]].title, *who(p), p["status"], sq.position, sq.prompt, sq.arm or "",
                    sq.kind, sq.formula_property or "", "" if a.number is None else a.number, "; ".join(a.choices or []), a.text or "",
                    int(a.via_voice), a.answered_at.isoformat()]])
    name = "all-studies" if study_id is None else re.sub(r"[^a-z0-9]+", "-", study_by_id[study_id].title.lower()).strip("-")[:50]
    filename = f"glowlab-{name}-{fmt}-{utcnow().strftime('%Y%m%d')}.csv"
    return filename, b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")  # BOM so Excel reads accents (e.g. São Paulo) correctly
