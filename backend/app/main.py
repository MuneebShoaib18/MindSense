"""FastAPI application entry point.

Routers live under /api/v1 and follow docs/design/api_contract_v1.md: auth, privacy and admin
(Phase 2), check-ins and the participant's results (Phase 3). Counselor routes follow later.
"""

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.errors import install_error_handlers
from app.api.routes import admin, auth, checkins, privacy, results
from app.core.db import get_db

app = FastAPI(title="MindSense API", version="0.2.0")
install_error_handlers(app)
for r in (auth.router, privacy.router, checkins.router, results.router, admin.router):
    app.include_router(r, prefix="/api/v1")


@app.get("/api/v1/health")
def health(db: Session = Depends(get_db)) -> dict:
    """Confirms the API is running and can reach PostgreSQL. Contains no user data."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
