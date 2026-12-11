from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    billing = "billing"
    technical = "technical"
    account = "account"
    shipping = "shipping"
    sales = "sales"
    other = "other"


class Urgency(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Sentiment(str, Enum):
    negative = "negative"
    neutral = "neutral"
    positive = "positive"


class Triage(BaseModel):
    category: Category
    urgency: Urgency
    sentiment: Sentiment
    language: str = Field(description="ISO 639-1 code of the ticket language, e.g. 'es' or 'en'")
    summary: str = Field(description="One sentence summary, in the ticket's language")
    needs_human: bool = Field(description="True if a human agent must handle it (legal threat, refund over policy, safety, angry VIP)")
    suggested_reply: str = Field(description="Short, polite first reply in the ticket's language")


class TicketIn(BaseModel):
    text: str = Field(min_length=3, max_length=8000)
    subject: str | None = None
