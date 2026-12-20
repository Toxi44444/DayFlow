from datetime import date

from pydantic import BaseModel, Field, field_validator


class DailyFortuneResponse(BaseModel):
    date: date
    zodiac_sign: str
    horoscope: str
    intention: str | None
    tarot_card: str | None
    tarot_meaning: str | None
    dice: int | None


class DailyIntentionUpdate(BaseModel):
    intention: str = Field(..., min_length=1, max_length=255)

    @field_validator("intention")
    @classmethod
    def validate_intention(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Намерение не может быть пустым.")
        return value
