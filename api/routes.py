from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from api.database import SessionDep
from api.models import Task
from api.schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Tasks"])

@router.post("/", status_code=status.HTTP_201_CREATED,
             response_model=TaskResponse,
             summary="Создание задачи")
async def create_task(task: TaskCreate, session: SessionDep):
    new_task = Task(
        title=task.title,
        description=task.description,
        is_completed=task.is_completed,
    )
    session.add(new_task)
    await session.commit()
    await session.refresh(new_task)
    return new_task

@router.get("/", summary="Получить список всех задач", response_model=list[TaskResponse])
async def get_all_tasks(session: SessionDep):
    result = await session.execute(select(Task).order_by(Task.title))
    tasks = result.scalars().all()
    return tasks

@router.get("/{task_id}", response_model=TaskResponse,summary="Получение 1 задачи по ID")
async def get_task_by_id(task_id: int,session: SessionDep):
    result = await session.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,)
    return task

@router.patch("/{task_id}", response_model=TaskResponse, summary="Обновить задачу")
async def update_task(task_id: int, task: TaskUpdate, session: SessionDep):
    result = await session.execute(
        select(Task).where(Task.id == task_id)
    )
    update_task = result.scalar_one_or_none()
    if update_task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    task_data = task.model_dump(exclude_unset=True)
    for key, value in task_data.items():
        setattr(update_task, key, value)
    await session.commit()
    await session.refresh(update_task)
    return update_task


@router.delete("/{task_id}",
               status_code=status.HTTP_204_NO_CONTENT,
               summary="Удаление задачи по ID")
async def delete_task_by_id(task_id: int, session: SessionDep):
    result = await session.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,)
    await session.delete(task)
    await session.commit()