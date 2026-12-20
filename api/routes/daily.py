import random
from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, update

from database import SessionDep
from models.daily import DailyFortune
from models.profile import Profile
from api.routes.profile import zodiac_sign
from schemas.daily import DailyFortuneResponse, DailyIntentionUpdate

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


async def get_or_create_daily(
    selected_date: date,
    session: SessionDep,
) -> DailyFortune:
    profile_result = await session.execute(select(Profile).where(Profile.id == 1))
    profile = profile_result.scalar_one_or_none()
    sign = zodiac_sign(profile.birth_date) if profile is not None else "Водолей"

    result = await session.execute(
        select(DailyFortune).where(DailyFortune.date == selected_date)
    )
    fortune = result.scalar_one_or_none()
    if fortune is not None:
        fortune.zodiac_sign = sign
        fortune.horoscope = HOROSCOPE_HINTS[sign]
        return fortune

    fortune = DailyFortune(
        date=selected_date,
        zodiac_sign=sign,
        horoscope=HOROSCOPE_HINTS[sign],
    )
    session.add(fortune)
    await session.flush()
    return fortune


@router.get("/{selected_date}", response_model=DailyFortuneResponse)
async def get_daily(selected_date: date, session: SessionDep):
    fortune = await get_or_create_daily(selected_date, session)
    await session.commit()
    await session.refresh(fortune)
    return fortune


@router.put("/{selected_date}/intention", response_model=DailyFortuneResponse)
async def set_daily_intention(
    selected_date: date,
    data: DailyIntentionUpdate,
    session: SessionDep,
):
    fortune = await get_or_create_daily(selected_date, session)
    fortune.intention = data.intention
    await session.commit()
    await session.refresh(fortune)
    return fortune


@router.delete("/{selected_date}/intention", response_model=DailyFortuneResponse)
async def delete_daily_intention(selected_date: date, session: SessionDep):
    fortune = await get_or_create_daily(selected_date, session)
    fortune.intention = None
    await session.commit()
    await session.refresh(fortune)
    return fortune


@router.post("/{selected_date}/tarot", response_model=DailyFortuneResponse)
async def draw_tarot(selected_date: date, session: SessionDep):
    fortune = await get_or_create_daily(selected_date, session)
    if fortune.tarot_card is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Карта Таро на этот день уже выбрана.",
        )

    tarot_card, tarot_meaning = random.choice(TAROT_CARDS)
    result = await session.execute(
        update(DailyFortune)
        .where(
            DailyFortune.id == fortune.id,
            DailyFortune.tarot_card.is_(None),
        )
        .values(tarot_card=tarot_card, tarot_meaning=tarot_meaning)
    )
    if result.rowcount != 1:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Карта Таро на этот день уже выбрана.",
        )

    await session.commit()
    await session.refresh(fortune)
    return fortune


@router.post("/{selected_date}/dice", response_model=DailyFortuneResponse)
async def roll_dice(selected_date: date, session: SessionDep):
    fortune = await get_or_create_daily(selected_date, session)
    fortune.dice = random.randint(1, 6)
    await session.commit()
    await session.refresh(fortune)
    return fortune
