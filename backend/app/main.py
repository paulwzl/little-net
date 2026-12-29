from fastapi import FastAPI

from app.api import auth, health
from app.api.errors import register_error_handlers

app = FastAPI(title="Little net API")
register_error_handlers(app)
app.include_router(health.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
