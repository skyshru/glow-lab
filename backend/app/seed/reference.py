"""Reference data for the mock seed. Everything here is FICTIONAL.

Edit freely: the generator reads these tables, so changing a weight changes the patterns in the data.
"""

# ----------------------------------------------------------------------------- consumers
AGE_BANDS = {"18-24": 0.20, "25-34": 0.33, "35-44": 0.24, "45-54": 0.14, "55+": 0.09}

SKIN_TYPES = {"oily": 0.26, "combination": 0.28, "normal": 0.14, "dry": 0.20, "sensitive": 0.12}

FITZPATRICK_LABELS = {
    1: "Very fair", 2: "Fair", 3: "Medium", 4: "Olive / wheatish", 5: "Brown", 6: "Deep brown",
}

# (city, climate, weight)
INDIA_CITIES = [
    ("Mumbai", "humid", 14), ("Delhi NCR", "dry", 15), ("Bengaluru", "temperate", 11), ("Chennai", "humid", 8),
    ("Kolkata", "humid", 8), ("Hyderabad", "hot", 8), ("Pune", "temperate", 6), ("Ahmedabad", "hot", 5),
    ("Jaipur", "hot", 4), ("Lucknow", "dry", 4), ("Kochi", "humid", 3), ("Chandigarh", "dry", 4),
    ("Guwahati", "humid", 3), ("Bhopal", "temperate", 3), ("Patna", "humid", 3),
]

# (country, city, climate, weight)
GLOBAL_CITIES = [
    ("United Kingdom", "London", "temperate", 8), ("United States", "New York", "temperate", 8),
    ("United States", "Houston", "humid", 4), ("France", "Paris", "temperate", 6),
    ("Germany", "Berlin", "temperate", 4), ("United Arab Emirates", "Dubai", "hot", 6),
    ("Saudi Arabia", "Riyadh", "hot", 3), ("Brazil", "São Paulo", "humid", 6),
    ("Nigeria", "Lagos", "humid", 5), ("Japan", "Tokyo", "humid", 5), ("Indonesia", "Jakarta", "humid", 5),
    ("South Korea", "Seoul", "temperate", 4), ("Australia", "Sydney", "temperate", 4),
    ("Canada", "Toronto", "dry", 3), ("South Africa", "Johannesburg", "dry", 3), ("Mexico", "Mexico City", "temperate", 4),
]
INDIA_SHARE = 0.60  # the insights team is India-led

# Fitzpatrick I..VI probabilities by country (default used when a country is not listed)
TONE_DEFAULT = [0.08, 0.20, 0.28, 0.22, 0.14, 0.08]
TONE_BY_COUNTRY = {
    "India": [0.01, 0.06, 0.25, 0.38, 0.24, 0.06],
    "United Kingdom": [0.12, 0.30, 0.30, 0.14, 0.09, 0.05],
    "France": [0.12, 0.30, 0.32, 0.14, 0.08, 0.04],
    "Germany": [0.14, 0.34, 0.30, 0.12, 0.07, 0.03],
    "Canada": [0.12, 0.30, 0.28, 0.14, 0.10, 0.06],
    "Australia": [0.15, 0.35, 0.30, 0.12, 0.06, 0.02],
    "Nigeria": [0.00, 0.00, 0.02, 0.08, 0.35, 0.55],
    "South Africa": [0.10, 0.18, 0.18, 0.14, 0.20, 0.20],
    "Brazil": [0.04, 0.14, 0.28, 0.28, 0.18, 0.08],
    "Mexico": [0.03, 0.12, 0.30, 0.30, 0.18, 0.07],
    "Japan": [0.02, 0.15, 0.42, 0.28, 0.10, 0.03],
    "South Korea": [0.03, 0.18, 0.44, 0.24, 0.08, 0.03],
    "Indonesia": [0.01, 0.08, 0.34, 0.34, 0.18, 0.05],
    "United Arab Emirates": [0.02, 0.10, 0.28, 0.34, 0.20, 0.06],
    "Saudi Arabia": [0.02, 0.10, 0.28, 0.34, 0.20, 0.06],
}

CONCERNS = [
    "acne & breakouts", "dark spots", "dullness", "dryness", "fine lines", "excess oil & shine",
    "uneven skin tone", "redness & sensitivity", "tanning & sun damage", "dark circles", "large pores",
]
# multipliers on the base weight of 1.0, by skin type
CONCERN_BY_SKIN = {
    "oily": {"acne & breakouts": 3, "excess oil & shine": 4, "large pores": 2.5, "dryness": 0.2},
    "combination": {"large pores": 1.6, "excess oil & shine": 1.8, "dryness": 1.4},
    "dry": {"dryness": 4, "fine lines": 1.5, "excess oil & shine": 0.1, "acne & breakouts": 0.5},
    "sensitive": {"redness & sensitivity": 4},
    "normal": {},
}
# which products a concern pulls a consumer towards (added to a base weight of 1)
PRODUCT_AFFINITY = {
    "serum": {"dark spots": 2.5, "dullness": 2.5, "uneven skin tone": 2.0, "fine lines": 1.0},
    "cream": {"dryness": 3.0, "fine lines": 1.5, "redness & sensitivity": 1.0},
    "sunscreen": {"tanning & sun damage": 3.0, "dark spots": 1.0, "uneven skin tone": 1.0},
}

# ----------------------------------------------------------------------------- products
PRODUCTS = [
    dict(
        slug="radiance-c-serum", name="Radiance C Serum", category="serum",
        description="Brightening vitamin C serum. Fictional prototype for Glow Lab (mock product).",
        key_actives="Ascorbic acid 10%, ferulic acid, vitamin E",
        viscosity_mpas=1800, oil_water_ratio=0.05, fragrance_level=2.0, ph=3.2,
    ),
    dict(
        slug="aqua-cushion-cream", name="Aqua Cushion Cream", category="cream",
        description="Rich hydrating cream. Fictional prototype for Glow Lab (mock product).",
        key_actives="Glycerin, hyaluronic acid, ceramides, shea butter",
        viscosity_mpas=45000, oil_water_ratio=0.28, fragrance_level=4.0, ph=5.6,
    ),
    dict(
        slug="daily-shield-spf50", name="Daily Shield SPF 50 Fluid", category="sunscreen",
        description="Broad-spectrum daily sunscreen fluid. Fictional prototype for Glow Lab (mock product).",
        key_actives="Broad-spectrum UV filters (SPF 50), niacinamide",
        viscosity_mpas=6000, oil_water_ratio=0.22, fragrance_level=3.0, ph=6.4,
    ),
]

# ----------------------------------------------------------------------------- beauty vocabulary
# term: (category, typical valence, definition, [(formula property, direction, weight), ...])
# direction +1: raising the property -> consumers say it more.  -1: lowering the property -> more.
VOCABULARY = {
    "lightweight": ("texture", "positive", "Barely felt on the skin; thin, airy feel.",
                    [("viscosity", -1, 0.8), ("oil_water_ratio", -1, 0.6)]),
    "watery": ("texture", "neutral", "Runs like water; very low body.", [("viscosity", -1, 0.9)]),
    "rich": ("texture", "neutral", "Dense, cushiony, full-bodied feel.",
             [("viscosity", 1, 0.7), ("oil_water_ratio", 1, 0.6)]),
    "creamy": ("texture", "positive", "Smooth, thick but spreadable.",
               [("viscosity", 1, 0.6), ("oil_water_ratio", 1, 0.4)]),
    "silky": ("texture", "positive", "Glides with a slippery, smooth feel.",
              [("viscosity", 1, 0.2), ("oil_water_ratio", 1, 0.3)]),
    "heavy": ("texture", "negative", "Feels thick and burdensome on the skin.",
              [("viscosity", 1, 0.8), ("oil_water_ratio", 1, 0.7)]),
    "sticky": ("finish", "negative", "Tacky film left on the skin after application.",
               [("viscosity", 1, 0.5), ("oil_water_ratio", -1, 0.3)]),
    "greasy": ("finish", "negative", "Skin looks and feels coated in oil; visible shine.",
               [("oil_water_ratio", 1, 0.9), ("viscosity", 1, 0.2)]),
    "dewy": ("finish", "positive", "Healthy, luminous glow without looking oily.",
             [("oil_water_ratio", 1, 0.5), ("viscosity", 1, 0.1)]),
    "matte": ("finish", "neutral", "Shine-free, powdery-smooth finish.", [("oil_water_ratio", -1, 0.7)]),
    "pilling": ("finish", "negative", "Product rolls into small flakes when rubbed or layered.",
                [("viscosity", 1, 0.4), ("oil_water_ratio", 1, 0.3)]),
    "white cast": ("finish", "negative", "Visible whitish/ashy film, mostly on deeper skin tones.", []),
    "absorbs fast": ("absorption", "positive", "Sinks in within seconds; no waiting before the next step.",
                     [("viscosity", -1, 0.7), ("oil_water_ratio", -1, 0.4)]),
    "slow to absorb": ("absorption", "negative", "Sits on top of the skin for a long time.",
                       [("viscosity", 1, 0.6), ("oil_water_ratio", 1, 0.5)]),
    "hydrating": ("benefit", "positive", "Skin feels moisturised and plump.",
                  [("viscosity", 1, 0.2), ("oil_water_ratio", 1, 0.3)]),
    "nourishing": ("benefit", "positive", "Skin feels fed, supple and cared for.",
                   [("oil_water_ratio", 1, 0.5), ("viscosity", 1, 0.4)]),
    "drying": ("benefit", "negative", "Skin feels tight or parched after use.",
               [("oil_water_ratio", -1, 0.6), ("viscosity", -1, 0.3)]),
    "strong scent": ("scent", "negative", "Fragrance is noticeable and overpowering.", [("fragrance_level", 1, 1.0)]),
    "no scent": ("scent", "positive", "Little or no noticeable fragrance.", [("fragrance_level", -1, 1.0)]),
    "pleasant scent": ("scent", "positive", "Fragrance is noticed and enjoyed.", [("fragrance_level", 1, 0.5)]),
    "tingling": ("sensation", "negative", "Tingle, sting or burn on application (low-pH actives, fragrance).",
                 [("ph", -1, 0.8), ("fragrance_level", 1, 0.2)]),
    "refreshing": ("sensation", "positive", "Cooling, fresh feel on application.",
                   [("viscosity", -1, 0.5), ("oil_water_ratio", -1, 0.3), ("fragrance_level", 1, 0.2)]),
}

# Words that would not be said about the same application
CONFLICTS = [
    ("lightweight", "heavy"), ("lightweight", "rich"), ("lightweight", "creamy"), ("greasy", "matte"),
    ("dewy", "matte"), ("absorbs fast", "slow to absorb"), ("strong scent", "no scent"),
    ("strong scent", "pleasant scent"), ("no scent", "pleasant scent"), ("watery", "creamy"), ("watery", "rich"),
    ("watery", "heavy"), ("hydrating", "drying"), ("nourishing", "drying"), ("silky", "pilling"),
    ("heavy", "absorbs fast"), ("lightweight", "slow to absorb"), ("matte", "nourishing"),
]

# How a consumer's own skin changes what they notice (added to the formula-driven score)
SKIN_BIAS = {
    "oily": {"greasy": 0.9, "heavy": 0.5, "matte": 0.3, "dewy": -0.4, "nourishing": -0.3},
    "combination": {"greasy": 0.3, "matte": 0.2},
    "dry": {"rich": 0.3, "nourishing": 0.4, "hydrating": 0.3, "drying": 0.5, "greasy": -0.5},
    "sensitive": {"tingling": 0.7, "strong scent": 0.5, "no scent": 0.4},
    "normal": {},
}
CLIMATE_BIAS = {
    "humid": {"sticky": 0.6, "heavy": 0.3, "greasy": 0.3, "refreshing": 0.3},
    "hot": {"sticky": 0.3, "greasy": 0.2, "refreshing": 0.3},
    "dry": {"drying": 0.3, "rich": 0.2, "nourishing": 0.2},
    "temperate": {},
}

# ----------------------------------------------------------------------------- review text
PHRASES = {
    "lightweight": ["it feels really lightweight on the skin", "so light I barely notice it", "lovely light texture"],
    "watery": ["the texture is very watery", "a bit runny and watery", "thin, watery consistency"],
    "rich": ["it's a rich formula", "rich texture that I love", "feels rich and cushiony"],
    "creamy": ["creamy and comforting", "a lovely creamy texture", "creamy but still spreadable"],
    "silky": ["silky smooth glide", "feels silky", "a silky finish"],
    "heavy": ["feels heavy on my face", "too heavy for daily use", "a bit heavy and thick"],
    "sticky": ["leaves a sticky film", "gets sticky, especially in the heat", "tacky feeling once it dries"],
    "greasy": ["leaves my face greasy", "turns greasy by midday", "feels oily and greasy"],
    "dewy": ["gives a nice dewy glow", "dewy finish without being shiny", "a healthy dewy look"],
    "matte": ["dries to a matte finish", "a nice matte look", "keeps the shine away"],
    "pilling": ["it pills when I layer other products over it", "rolls into little bits if I use too much", "I get pilling under makeup"],
    "white cast": ["leaves a white cast on my skin", "a noticeable white cast", "ashy white cast, worse in photos"],
    "absorbs fast": ["absorbs fast", "sinks in within seconds", "absorbs quickly, no waiting around"],
    "slow to absorb": ["takes ages to absorb", "slow to absorb and sits on top", "needs a long time to sink in"],
    "hydrating": ["really hydrating", "my skin feels hydrated all day", "great hydration"],
    "nourishing": ["feels nourishing", "my skin feels well nourished", "nourishing without being fussy"],
    "drying": ["leaves my skin feeling tight and dry", "a little drying", "feels drying after a few hours"],
    "strong scent": ["the fragrance is too strong", "strong perfume smell", "the scent is overpowering"],
    "no scent": ["barely any scent, which I like", "no noticeable fragrance", "the fragrance is very subtle"],
    "pleasant scent": ["smells lovely", "pleasant fresh scent", "nice light fragrance"],
    "tingling": ["a tingling sensation on application", "stings a little at first", "a slight burning tingle"],
    "refreshing": ["feels refreshing", "cooling and refreshing", "such a fresh feel"],
}
CLOSERS = {
    5: ["Will definitely repurchase.", "Love it!", "A new favourite for me."],
    4: ["Happy with it overall.", "Would recommend.", "Pretty good."],
    3: ["It's okay, nothing special.", "Decent, but not amazing.", "Mixed feelings."],
    2: ["Not really for me.", "Disappointed.", "Probably won't buy again."],
    1: ["Would not buy again.", "Stopped using it.", "Really did not work for me."],
}
CONCERN_HELPED = {
    "serum": {"dark spots", "dullness", "uneven skin tone"},
    "cream": {"dryness", "fine lines"},
    "sunscreen": {"tanning & sun damage"},
}
