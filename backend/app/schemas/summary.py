from pydantic import BaseModel, Field


class Counts(BaseModel):
    consumers: int
    consumer_concern_records: int
    products: int
    reviews: int
    review_descriptor_links: int
    vocabulary_terms: int
    vocabulary_formula_links: int


class FormulaAttributes(BaseModel):
    viscosity_mpas: float = Field(description="Viscosity in mPa·s")
    oil_water_ratio: float = Field(description="Oil-phase fraction, 0 to 1")
    fragrance_level: float = Field(description="0 (none) to 10 (strong)")
    ph: float


class TermCount(BaseModel):
    term: str
    mentions: int


class ProductSummary(BaseModel):
    slug: str
    name: str
    category: str
    formula: FormulaAttributes
    review_count: int
    avg_rating: float
    repurchase_rate: float
    top_descriptors: list[TermCount]


class ConsumerSummary(BaseModel):
    by_age_band: dict[str, int]
    by_skin_type: dict[str, int]
    by_skin_tone: dict[str, int]
    by_country: dict[str, int]
    india_share: float
    top_regions: dict[str, int]
    top_concerns: dict[str, int]
    stored_fields: list[str] = Field(description="Every column kept per consumer: proves there is no personal data")


class RatingSummary(BaseModel):
    overall_avg: float
    distribution: dict[str, int]
    avg_by_product_and_skin_type: dict[str, dict[str, float]]


class VocabularySummary(BaseModel):
    terms: int
    by_category: dict[str, int]
    terms_without_formula_link: list[str]
    example_links: dict[str, list[str]]


class PatternCheck(BaseModel):
    id: str
    title: str
    group_a: str
    value_a: float
    group_b: str
    value_b: float
    expectation: str
    passed: bool


class Integrity(BaseModel):
    consumers_without_reviews: int
    reviews_without_descriptors: int
    foreign_key_violations: int


class Summary(BaseModel):
    mock_data_notice: str
    seed: dict[str, str]
    counts: Counts
    consumers: ConsumerSummary
    products: list[ProductSummary]
    ratings: RatingSummary
    vocabulary: VocabularySummary
    pattern_checks: list[PatternCheck]
    integrity: Integrity
