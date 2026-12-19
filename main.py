from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from api.routes.daily import router as daily_router
from api.routes.habits import router as habit_router
from api.routes.news import router as news_router
from api.routes.profile import router as profile_router
from api.routes.tasks import router as task_router

app = FastAPI(title="Day Flow")

app.include_router(habit_router)
app.include_router(profile_router)
app.include_router(daily_router)
app.include_router(news_router)
app.include_router(task_router)

static_dir = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
