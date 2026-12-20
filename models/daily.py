from datetime import date

from sqlalchemy import Date, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base


class DailyFortune(Base):
    __tablename__ = "daily_fortunes"
    __table_args__ = (UniqueConstraint("date", name="uq_daily_fortune_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    zodiac_sign: Mapped[str] = mapped_column(String(30), nullable=False)
    horoscope: Mapped[str] = mapped_column(Text, nullable=False)
    intention: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tarot_card: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tarot_meaning: Mapped[str | None] = mapped_column(Text, nullable=True)
    dice: Mapped[int | None] = mapped_column(Integer, nullable=True)
