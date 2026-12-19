import random
from datetime import date

from fastapi import APIRouter
from sqlalchemy import select

from api.database import SessionDep
from api.models import DailyFortune, Profile
from api.routes.profile import zodiac_sign
from api.schemas import DailyFortuneResponse

router = APIRouter(prefix="/daily", tags=["Daily"])


TAROT_CARDS = [
    ("Солнце", "Ясность, уверенность и удачный новый поворот."),
    ("Луна", "Интуиция и внимание к скрытым эмоциям."),
    ("Звезда", "Надежда, вдохновение и восстановление сил."),
    ("Колесо Фортуны", "Перемены и новые возможности."),
    ("Маг", "Время использовать имеющиеся ресурсы."),
]


HOROSCOPE_HINTS = {
    "Овен": "Действуйте решительно, но оставьте время для короткого перерыва.",
    "Телец": "Стабильность поможет принять важное решение.",
    "Близнецы": "Разговоры принесут полезную новую информацию.",
    "Рак": "Позвольте себе внимание к близким и собственному отдыху.",
    "Лев": "Проявите инициативу там, где готовы взять ответственность.",
    "Дева": "Планирование мелких деталей даст заметный результат.",
    "Весы": "Ищите баланс и не откладывайте нужный разговор.",
    "Скорпион": "Сосредоточьтесь на одной важной задаче.",
    "Стрелец": "Новый взгляд на привычную тему принесёт пользу.",
    "Козерог": "Последовательные шаги укрепят ваши планы.",
    "Водолей": "Необычный подход поможет найти решение.",
    "Рыбы": "Доверяйте интуиции, но проверяйте факты.",
}


@router.get("/{selected_date}", response_model=DailyFortuneResponse)
async def get_daily(selected_date: date, session: SessionDep):
    result = await session.execute(
        select(DailyFortune).where(DailyFortune.date == selected_date)
    )
    fortune = result.scalar_one_or_none()
    if fortune is not None:
        return fortune

    profile_result = await session.execute(select(Profile).where(Profile.id == 1))
    profile = profile_result.scalar_one_or_none()
    sign = (
        zodiac_sign(profile.birth_date)
        if profile is not None and profile.birth_date
        else "Водолей"
    )

    tarot_card, tarot_meaning = random.choice(TAROT_CARDS)
    fortune = DailyFortune(
        date=selected_date,
        zodiac_sign=sign,
        horoscope=HOROSCOPE_HINTS[sign],
        tarot_card=tarot_card,
        tarot_meaning=tarot_meaning,
        dice=random.randint(1, 6),
    )
    session.add(fortune)
    await session.commit()
    await session.refresh(fortune)
    return fortune


@router.post("/{selected_date}/reroll", response_model=DailyFortuneResponse)
async def reroll_daily(selected_date: date, session: SessionDep):
    result = await session.execute(
        select(DailyFortune).where(DailyFortune.date == selected_date)
    )
    fortune = result.scalar_one_or_none()
    if fortune is None:
        return await get_daily(selected_date, session)

    tarot_card, tarot_meaning = random.choice(TAROT_CARDS)
    fortune.tarot_card = tarot_card
    fortune.tarot_meaning = tarot_meaning
    fortune.dice = random.randint(1, 6)
    await session.commit()
    await session.refresh(fortune)
    return fortune
