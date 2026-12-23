"""Question building blocks and the three Study Builder templates (survey, A/B concept test, blind product test).

Every function returns plain dicts shaped like a StudyQuestion row:
  kind, prompt, help_text, required, config, formula_property, arm, product_id
Slider config carries `formula_direction`: +1 means a HIGHER score means a HIGHER value of the formula property
(thickness -> viscosity); -1 means the opposite (quick absorption -> lower viscosity; tingling -> lower pH).
"""

import re

FACES = [
    {"value": 1, "emoji": "😞", "label": "Very unhappy"},
    {"value": 2, "emoji": "🙁", "label": "Unhappy"},
    {"value": 3, "emoji": "😐", "label": "Neutral"},
    {"value": 4, "emoji": "🙂", "label": "Happy"},
    {"value": 5, "emoji": "😍", "label": "Love it"},
]
KINDS = ("emoji", "slider", "single", "multi", "text")
ROLES = ("overall", "intent")  # overall = headline rating; intent = purchase intent
FORMULA_PROPERTIES = ("viscosity", "oil_water_ratio", "fragrance_level", "ph")

BUY_OPTIONS = [("definitely", "Definitely"), ("probably", "Probably"), ("not_sure", "Not sure"),
               ("probably_not", "Probably not"), ("no", "No")]


def faces(*labels):
    return [{**f, "label": label} for f, label in zip(FACES, labels)]


def opts(*pairs):
    return [{"value": v, "label": label} for v, label in pairs]


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "option"


def _q(kind, prompt, *, help_text=None, required=True, config=None, prop=None):
    return dict(kind=kind, prompt=prompt, help_text=help_text, required=required, config=config or {},
                formula_property=prop, arm=None, product_id=None)


def emoji(prompt, options=None, help_text=None, role=None):
    config = {"options": options or FACES}
    if role:
        config["role"] = role
    return _q("emoji", prompt, help_text=help_text, config=config)


def slider(prompt, lo, hi, prop=None, help_text=None, inverse=False):
    config = {"min": 0, "max": 10, "step": 1, "min_label": lo, "max_label": hi}
    if prop:
        config["formula_direction"] = -1 if inverse else 1
    return _q("slider", prompt, help_text=help_text, config=config, prop=prop)


def single(prompt, options, help_text=None, role=None):
    config = {"options": options}
    if role:
        config["role"] = role
    return _q("single", prompt, help_text=help_text, config=config)


def words(terms, definitions, prompt="Which words describe how it feels?"):
    options = [{"value": t, "label": t[:1].upper() + t[1:], "hint": definitions.get(t, "")} for t in terms]
    return _q("multi", prompt, help_text="Pick up to 4.", config={"options": options, "max_select": 4})


def text(prompt="Anything else you'd like our scientists to know?", help_text="Type it, or tap the microphone and say it."):
    return _q("text", prompt, help_text=help_text, required=False, config={"max_length": 600})


def buy(prompt="Would you buy it?"):
    return single(prompt, opts(*BUY_OPTIONS), role="intent")


def tag(questions, arm=None, product_id=None):
    for q in questions:
        q["arm"], q["product_id"] = arm, product_id
    return questions


CATEGORY_TERMS = {
    "serum": ["lightweight", "watery", "sticky", "absorbs fast", "tingling", "refreshing", "strong scent", "no scent",
              "dewy", "matte", "drying", "hydrating"],
    "cream": ["rich", "creamy", "heavy", "greasy", "nourishing", "slow to absorb", "silky", "dewy", "hydrating",
              "pilling", "sticky", "strong scent"],
    "sunscreen": ["lightweight", "greasy", "pilling", "white cast", "sticky", "matte", "dewy", "absorbs fast",
                  "strong scent", "no scent", "silky", "refreshing"],
}


def standard_questions(category: str, name: str, definitions: dict, noun: str | None = None) -> list[dict]:
    """The standard questionnaire for a product category (what the three seeded studies use).
    noun: what to call the product in prompts. Blind tests pass "sample" so the wording never reveals the product."""
    terms = CATEGORY_TERMS[category]
    if category == "serum":
        return [
            emoji(f"Overall, how do you feel about {name}?", role="overall"),
            slider(f"How thick does the {noun or 'serum'} feel when you first take it out?", "Watery", "Thick and rich", "viscosity"),
            slider("How quickly does it sink into your skin?", "Very slowly", "Instantly", "viscosity", inverse=True),
            slider("Do you feel any tingling or stinging?", "Not at all", "A lot", "ph", inverse=True,
                   help_text="Think about the first minute after applying."),
            slider("How strong is the scent?", "No scent", "Very strong", "fragrance_level"),
            words(terms, definitions),
            single("When do you usually use it?", opts(("morning", "Morning"), ("evening", "Evening"),
                                                        ("both", "Morning and evening"), ("irregular", "Not regularly"))),
            buy(), text(),
        ]
    if category == "cream":
        return [
            emoji(f"Overall, how do you feel about {name}?", role="overall"),
            slider(f"How rich or heavy does the {noun or 'cream'} feel?", "Light", "Heavy and rich", "viscosity"),
            slider("How greasy or shiny does your skin look 10 minutes later?", "Matte", "Very greasy", "oil_water_ratio"),
            slider("How quickly does it absorb?", "Very slowly", "Instantly", "viscosity", inverse=True),
            emoji("How moisturised does your skin feel after 2 hours?",
                  faces("Very dry", "A bit dry", "Okay", "Moisturised", "Deeply moisturised")),
            slider("How strong is the scent?", "No scent", "Very strong", "fragrance_level"),
            words(terms, definitions),
            single("Where do you apply it?", opts(("face", "Face"), ("neck", "Neck"), ("both", "Face and neck"), ("body", "Body"))),
            buy(), text(),
        ]
    return [  # sunscreen
        emoji(f"Overall, how do you feel about {name}?", role="overall"),
        slider("How easily does it spread on your skin?", "Hard to spread", "Glides easily", "viscosity", inverse=True),
        slider("How greasy or shiny do you look after it dries?", "Matte", "Very greasy", "oil_water_ratio"),
        slider("Does it leave a white cast?", "None at all", "Very visible", help_text="Look in a mirror or a photo in daylight."),
        emoji("How comfortable is it under makeup?", faces("Pills badly", "Not great", "Okay", "Comfortable", "Perfect")),
        slider("How strong is the scent?", "No scent", "Very strong", "fragrance_level"),
        words(terms, definitions),
        single("How often do you reapply?", opts(("never", "I don't"), ("once", "Once a day"), ("twice", "Twice a day"),
                                                  ("more", "More than twice"))),
        buy(), text(),
    ]


# ----------------------------------------------------------------------------- the three builder templates
TEMPLATES = [
    dict(id="survey", name="Product survey", kind="survey", needs="product",
         summary="The standard questionnaire for one product: overall rating, texture and scent sliders, descriptive words, purchase intent.",
         minutes=4),
    dict(id="ab_concept", name="A/B concept test", kind="ab_concept", needs="concepts",
         summary="Show two concepts and see which one wins: appeal and fit for each, a head-to-head choice and the reason why.",
         minutes=3),
    dict(id="blind_test", name="Blind product test", kind="blind_test", needs="samples",
         summary="One or two unlabelled samples with neutral codes, so opinions are about the formula, not the brand.",
         minutes=5),
]


def survey_template(category, name, definitions, product_id):
    questions = tag(standard_questions(category, name, definitions), product_id=product_id)
    return dict(
        title=f"{name}: product survey", public_title=None, kind="survey", est_minutes=4,
        description=f"Tell us how {name} feels and performs on your skin.", settings={}, questions=questions,
    )


def blind_template(samples, definitions):
    """samples: [{"code": "417", "category": "serum", "product_id": 1, "name": "Radiance C Serum"}, ...] (1 or 2)."""
    questions = []
    for s in samples:
        label = f"Sample {s['code']}"
        block = standard_questions(s["category"], label, definitions, noun="sample")
        sensory = [q for q in block if q["kind"] in ("emoji", "slider", "multi")]
        questions += tag(sensory, arm=label, product_id=s["product_id"])
    labels = [f"Sample {s['code']}" for s in samples]
    if len(samples) == 2:
        questions.append(single("Which sample do you prefer?",
                                [{"value": slugify(l), "label": l} for l in labels] + [{"value": "no_preference", "label": "No preference"}]))
    for s in samples:
        questions += tag([buy(f"Would you buy Sample {s['code']}?")], arm=f"Sample {s['code']}", product_id=s["product_id"])
    questions.append(text())
    code_text = " and ".join(labels)
    return dict(
        title="Blind test: " + " vs ".join(s["name"] for s in samples),
        public_title=f"Blind product test: {code_text}",
        kind="blind_test", est_minutes=5 if len(samples) == 1 else 7,
        description=f"Try {code_text} and tell us what you think. You won't be told what they are until we're done.",
        settings={"samples": [{"code": s["code"], "product_id": s["product_id"]} for s in samples]}, questions=questions,
    )


def ab_template(a, b):
    """a, b: {"name": ..., "description": ...}"""
    questions = []
    for arm, c in (("Concept A", a), ("Concept B", b)):
        about = f"{arm}: {c['name']}. {c['description']}".strip()
        questions += tag([
            emoji(f"How appealing is {arm} ({c['name']})?", help_text=about, role="overall"),
            slider(f"How well would {c['name']} fit into your routine?", "Not at all", "Perfectly"),
            slider(f"How different is {c['name']} from what you use now?", "Same as now", "Completely new"),
            buy(f"Would you buy {c['name']}?"),
        ], arm=arm)
    questions += [
        single("Which concept would you choose?", [{"value": "a", "label": f"Concept A: {a['name']}"},
                                                    {"value": "b", "label": f"Concept B: {b['name']}"},
                                                    {"value": "neither", "label": "Neither"}]),
        text("What made you choose it?", help_text="Optional. Type it, or tap the microphone and say it."),
    ]
    return dict(
        title=f"Concept test: {a['name']} vs {b['name']}", public_title=None, kind="ab_concept", est_minutes=3,
        description="Two new ideas, and we'd like your honest first reaction to each.",
        settings={"concepts": {"A": a, "B": b}}, questions=questions,
    )
