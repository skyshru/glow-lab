import datetime as dt

from pydantic import BaseModel, Field


class AnswerIn(BaseModel):
    number: float | None = None  # emoji rating or slider value
    text: str | None = Field(default=None, max_length=2000)
    choices: list[str] | None = Field(default=None, max_length=20)  # selected option values
    via_voice: bool = False  # the consumer used voice dictation for this answer


class AnswerOut(BaseModel):
    number: float | None = None
    text: str | None = None
    choices: list[str] | None = None
    via_voice: bool = False


class ConsumerOut(BaseModel):
    code: str
    age_band: str
    skin_type: str
    skin_tone: str
    country: str
    region: str
    label: str  # "Oily skin · Mumbai · 25-34"


class ProductOut(BaseModel):
    slug: str
    name: str
    category: str


class StudyCard(BaseModel):
    participation_id: int
    study_id: int
    title: str
    description: str
    est_minutes: int
    product: ProductOut | None
    status: str  # invited | in_progress | completed
    questions_total: int
    questions_answered: int


class DiaryEntryOut(BaseModel):
    id: int
    entry_date: dt.date
    mood: int
    skin_rating: int
    note: str | None
    note_via_voice: bool = False
    photo_url: str | None
    photo_consent: bool


class DiaryOverview(BaseModel):
    today: DiaryEntryOut | None
    streak: int
    recent: list[DiaryEntryOut]


class HomeOut(BaseModel):
    consumer: ConsumerOut
    studies: list[StudyCard]
    diary: DiaryOverview


class QuestionOut(BaseModel):
    id: int
    position: int
    kind: str
    prompt: str
    help_text: str | None
    required: bool
    config: dict
    arm: str | None = None


class ParticipationOut(BaseModel):
    participation_id: int
    status: str
    study: StudyCard
    intro: str
    questions: list[QuestionOut]
    answers: dict[int, AnswerOut]


class ProgressOut(BaseModel):
    status: str
    answered: int
    total: int


class CompletionOut(BaseModel):
    status: str
    study_title: str
    product_name: str | None
    answered: int
    total: int
