from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from database import SessionDep
from models.tasks import DailyTask
from schemas.tasks import DailyTaskCreate, DailyTaskResponse, DailyTaskUpdate

router = APIRouter(prefix="/tasks", tags=["Daily tasks"])


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=DailyTaskResponse)
async def create_task(task_data: DailyTaskCreate, session: SessionDep):
    task = DailyTask(
        title=task_data.title,
        description=task_data.description,
        scheduled_date=task_data.scheduled_date,
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


@router.get("/", response_model=list[DailyTaskResponse])
async def get_tasks(task_date: date, session: SessionDep):
    result = await session.execute(
        select(DailyTask)
        .where(DailyTask.scheduled_date == task_date)
        .order_by(DailyTask.id)
    )
    return result.scalars().all()


@router.patch("/{task_id}", response_model=DailyTaskResponse)
async def update_task(
    task_id: int,
    task_data: DailyTaskUpdate,
    session: SessionDep,
):
    result = await session.execute(select(DailyTask).where(DailyTask.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    for key, value in task_data.model_dump(exclude_unset=True).items():
        setattr(task, key, value)

    await session.commit()
    await session.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, session: SessionDep):
    result = await session.execute(select(DailyTask).where(DailyTask.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    await session.delete(task)
    await session.commit()
