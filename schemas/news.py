from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NewsArticleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source: str
    url: str
    category: str
    published_at: datetime | None
    summary: str | None
    reason: str
    rating: str | None = None


class NewsFeedbackUpdate(BaseModel):
    rating: str = Field(pattern="^(interesting|not_interesting)$")
