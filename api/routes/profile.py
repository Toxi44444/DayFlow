from datetime import date

from fastapi import APIRouter
from sqlalchemy import select

from database import SessionDep
from models.profile import Profile
from schemas.profile import ProfileResponse, ProfileUpdate

router = APIRouter(prefix="/profile", tags=["Profile"])


def zodiac_sign(birth_date: date) -> str:
    month_day = (birth_date.month, birth_date.day)
    if month_day >= (12, 22) or month_day <= (1, 19):
        return "Козерог"
    signs = [
        ((1, 20), (2, 18), "Водолей"),
        ((2, 19), (3, 20), "Рыбы"),
        ((3, 21), (4, 19), "Овен"),
        ((4, 20), (5, 20), "Телец"),
        ((5, 21), (6, 20), "Близнецы"),
        ((6, 21), (7, 22), "Рак"),
        ((7, 23), (8, 22), "Лев"),
        ((8, 23), (9, 22), "Дева"),
        ((9, 23), (10, 22), "Весы"),
        ((10, 23), (11, 21), "Скорпион"),
        ((11, 22), (12, 21), "Стрелец"),
    ]
    for start, end, sign in signs:
        if start <= month_day <= end:
            return sign
    return "Козерог"


def calculate_age(birth_date: date) -> int:
    today = date.today()
    return today.year - birth_date.year - (
        int((today.month, today.day) < (birth_date.month, birth_date.day))
    )


@router.get("/", response_model=ProfileResponse)
async def get_profile(session: SessionDep) -> ProfileResponse:
    result = await session.execute(select(Profile).where(Profile.id == 1))
    profile = result.scalar_one_or_none()
    if profile is None:
        return ProfileResponse(
            id=0,
            name=None,
            birth_date=None,
            interests=[],
            age=None,
            zodiac_sign=None,
        )

    birth_date = profile.birth_date
    age = calculate_age(birth_date) if birth_date is not None else None
    sign = zodiac_sign(birth_date) if birth_date is not None else None
    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        birth_date=profile.birth_date,
        interests=profile.interests or [],
        age=age,
        zodiac_sign=sign,
    )


@router.put("/", response_model=ProfileResponse)
async def save_profile(
    profile_data: ProfileUpdate,
    session: SessionDep,
) -> ProfileResponse:
    result = await session.execute(select(Profile).where(Profile.id == 1))
    profile = result.scalar_one_or_none()

    if profile is None:
        profile = Profile(id=1)
        session.add(profile)

    profile.name = profile_data.name
    profile.birth_date = profile_data.birth_date
    profile.interests = profile_data.interests

    await session.commit()
    await session.refresh(profile)

    birth_date = profile.birth_date
    age = calculate_age(birth_date) if birth_date is not None else None
    sign = zodiac_sign(birth_date) if birth_date is not None else None
    return ProfileResponse(
        id=profile.id,
        name=profile.name,
        birth_date=profile.birth_date,
        interests=profile.interests or [],
        age=age,
        zodiac_sign=sign,
    )
