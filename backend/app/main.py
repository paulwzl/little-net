from fastapi import FastAPI

from app.api import audit_logs, auth, health, user_sessions, users
from app.api.errors import register_error_handlers

app = FastAPI(title="Little net API")
register_error_handlers(app)
app.include_router(health.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(user_sessions.router, prefix="/api/v1")
app.include_router(audit_logs.router, prefix="/api/v1")
