from typing import Literal

from pydantic import BaseModel, Field

Kind = Literal["emoji", "slider", "single", "multi", "text"]
FormulaProperty = Literal["viscosity", "oil_water_ratio", "fragrance_level", "ph"]


class QuestionIn(BaseModel):
    kind: Kind
    prompt: str = Field(min_length=1, max_length=240)
    help_text: str | None = Field(default=None, max_length=240)
    required: bool = True
    config: dict = Field(default_factory=dict)
    formula_property: FormulaProperty | None = None
    arm: str | None = Field(default=None, max_length=40)
    product_id: int | None = None


class StudyIn(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    public_title: str | None = Field(default=None, max_length=120)
    description: str = Field(default="", max_length=400)
    kind: Literal["survey", "ab_concept", "blind_test"] = "survey"
    settings: dict = Field(default_factory=dict)
    questions: list[QuestionIn] = Field(min_length=1, max_length=25)


class Concept(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    description: str = Field(default="", max_length=200)


class DraftIn(BaseModel):
    product_id: int | None = None
    product_b_id: int | None = None
    concept_a: Concept | None = None
    concept_b: Concept | None = None


class AudienceIn(BaseModel):
    skin_types: list[str] = Field(default_factory=list, max_length=10)
    age_bands: list[str] = Field(default_factory=list, max_length=10)
    regions: list[str] = Field(default_factory=list, max_length=20)
