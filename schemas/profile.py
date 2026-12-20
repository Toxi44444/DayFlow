from datetime import date
from unicodedata import category

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    birth_date: date
    interests: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return value

        if not _contains_only_letters(value):
            raise ValueError("Имя может содержать только буквы без пробелов.")
        return value

    @field_validator("interests")
    @classmethod
    def validate_interests(cls, values: list[str]) -> list[str]:
        if any(not _contains_only_letters(value) for value in values):
            raise ValueError(
                "Каждый интерес может содержать только буквы без пробелов."
            )
        return values

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value: date) -> date:
        if not date(1950, 1, 1) <= value <= date.today():
            raise ValueError(
                "Дата рождения должна быть не раньше 01.01.1950 "
                "и не позже сегодняшнего дня."
            )
        return value


def _contains_only_letters(value: str) -> bool:
    return bool(value) and any(
        category(character).startswith("L") for character in value
    ) and all(category(character)[0] in ("L", "M") for character in value)


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    birth_date: date | None
    interests: list[str]
    age: int | None = None
    zodiac_sign: str | None = None
