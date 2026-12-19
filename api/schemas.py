from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class HabitCreate(BaseModel):
    model_config = ConfigDict(strict=True)

    title: str = Field(..., min_length=1, max_length=100)
    description: str | None = Field(default=None, min_length=0, max_length=255)
    is_active: bool = True


class HabitUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None


class HabitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    is_active: bool


class HabitCompletionUpdate(BaseModel):
    is_completed: bool


class HabitCompletionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    habit_id: int
    date: date
    is_completed: bool


class CalendarEntry(BaseModel):
    habit_id: int
    title: str
    description: str | None
    is_completed: bool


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


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    birth_date: date | None = None
    interests: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date | None) -> date | None:
        if value is not None and not date(1950, 1, 1) <= value <= date.today():
            raise ValueError(
                "Дата рождения должна быть не раньше 01.01.1950 "
                "и не позже сегодняшнего дня."
            )
        return value


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    birth_date: date | None
    interests: list[str]
    age: int | None = None
    zodiac_sign: str | None = None


class DailyFortuneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: date
    zodiac_sign: str
    horoscope: str
    tarot_card: str
    tarot_meaning: str
    dice: int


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