"""Import every model here so Base.metadata knows all tables."""

from .ai import AiOutput
from .consumer import Consumer, ConsumerConcern
from .diary import DiaryEntry
from .meta import SeedInfo
from .product import Product
from .scientist import STATUSES, InsightStatus
from .review import Review, ReviewDescriptor
from .study import Answer, Participation, Study, StudyQuestion
from .vocabulary import FORMULA_PROPERTIES, VocabularyFormulaLink, VocabularyTerm

__all__ = [
    "Consumer", "ConsumerConcern", "SeedInfo", "Product", "Review", "ReviewDescriptor",
    "VocabularyTerm", "VocabularyFormulaLink", "FORMULA_PROPERTIES",
    "Study", "StudyQuestion", "Participation", "Answer", "DiaryEntry", "AiOutput", "InsightStatus", "STATUSES",
]
