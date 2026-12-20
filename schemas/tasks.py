from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class DailyTaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    scheduled_date: date


class DailyTaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    is_completed: bool | None = None


class DailyTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    scheduled_date: date
    is_completed: bool
