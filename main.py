from fastapi import FastAPI
from api.routes import router as task_router

app = FastAPI(title="Day Flow")

app.include_router(task_router)
