from fastapi import FastAPI

from app.api import health

app = FastAPI(title="Little net API")
app.include_router(health.router, prefix="/api/v1")
