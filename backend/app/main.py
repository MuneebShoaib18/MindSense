"""FastAPI application entry point.

Phase 1 exposes only a health check. Feature routers (auth, privacy, check-ins, results,
counselor, admin) are added under /api/v1 in later phases, following docs/design/api_contract_v1.md.
"""

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.db import get_db

app = FastAPI(title="MindSense API", version="0.1.0")


@app.get("/api/v1/health")
def health(db: Session = Depends(get_db)) -> dict:
    """Confirms the API is running and can reach PostgreSQL. Contains no user data."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
