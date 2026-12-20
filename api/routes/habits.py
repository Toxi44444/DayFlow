from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from database import SessionDep
from models.habits import Habit, HabitCompletion
from schemas.habits import (
    CalendarEntry,
    HabitCompletionResponse,
    HabitCompletionUpdate,
    HabitCreate,
    HabitResponse,
    HabitUpdate,
)

router = APIRouter(prefix="/habits", tags=["Habits"])


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=HabitResponse)
async def create_habit(habit: HabitCreate, session: SessionDep):
    new_habit = Habit(
        title=habit.title,
        description=habit.description,
        is_active=habit.is_active,
    )
    session.add(new_habit)
    await session.commit()
    await session.refresh(new_habit)
    return new_habit


@router.get("/", response_model=list[HabitResponse],summary="Получить весь список")
async def get_habits(session: SessionDep):
    result = await session.execute(select(Habit).order_by(Habit.title))
    return result.scalars().all()


@router.get("/{habit_id}", response_model=HabitResponse)
async def get_habit(habit_id: int, session: SessionDep):
    result = await session.execute(select(Habit).where(Habit.id == habit_id))
    habit = result.scalar_one_or_none()
    if habit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return habit


@router.patch("/{habit_id}", response_model=HabitResponse)
async def update_habit(habit_id: int, habit: HabitUpdate, session: SessionDep):
    result = await session.execute(select(Habit).where(Habit.id == habit_id))
    existing_habit = result.scalar_one_or_none()
    if existing_habit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    for key, value in habit.model_dump(exclude_unset=True).items():
        setattr(existing_habit, key, value)

    await session.commit()
    await session.refresh(existing_habit)
    return existing_habit


@router.delete("/{habit_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_habit(habit_id: int, session: SessionDep):
    result = await session.execute(select(Habit).where(Habit.id == habit_id))
    habit = result.scalar_one_or_none()
    if habit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    await session.delete(habit)
    await session.commit()


@router.put(
    "/{habit_id}/completions/{completion_date}",
    response_model=HabitCompletionResponse,
)
async def set_habit_completion(
    habit_id: int,
    completion_date: date,
    completion: HabitCompletionUpdate,
    session: SessionDep,
):
    habit_result = await session.execute(select(Habit).where(Habit.id == habit_id))
    if habit_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    result = await session.execute(
        select(HabitCompletion).where(
            HabitCompletion.habit_id == habit_id,
            HabitCompletion.date == completion_date,
        )
    )
    existing_completion = result.scalar_one_or_none()

    if existing_completion is None:
        existing_completion = HabitCompletion(
            habit_id=habit_id,
            date=completion_date,
            is_completed=completion.is_completed,
        )
        session.add(existing_completion)
    else:
        existing_completion.is_completed = completion.is_completed

    await session.commit()
    await session.refresh(existing_completion)
    return existing_completion


@router.get(
    "/{habit_id}/completions",
    response_model=list[HabitCompletionResponse],
)
async def get_habit_history(
    habit_id: int,
    session: SessionDep,
    from_date: date | None = None,
    to_date: date | None = None,
):
    habit_result = await session.execute(select(Habit).where(Habit.id == habit_id))
    if habit_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    statement = select(HabitCompletion).where(HabitCompletion.habit_id == habit_id)
    if from_date is not None:
        statement = statement.where(HabitCompletion.date >= from_date)
    if to_date is not None:
        statement = statement.where(HabitCompletion.date <= to_date)

    statement = statement.order_by(HabitCompletion.date)
    result = await session.execute(statement)
    return result.scalars().all()


@router.get("/calendar/{calendar_date}", response_model=list[CalendarEntry])
async def get_calendar_day(calendar_date: date, session: SessionDep):
    habits_result = await session.execute(
        select(Habit).where(Habit.is_active.is_(True)).order_by(Habit.title)
    )
    habits = habits_result.scalars().all()

    completions_result = await session.execute(
        select(HabitCompletion).where(HabitCompletion.date == calendar_date)
    )
    completions = {
        completion.habit_id: completion.is_completed
        for completion in completions_result.scalars().all()
    }

    return [
        CalendarEntry(
            habit_id=habit.id,
            title=habit.title,
            description=habit.description,
            is_completed=completions.get(habit.id, False),
        )
        for habit in habits
    ]
