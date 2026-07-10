from fastapi import APIRouter

from app.core.config import APP_NAME, APP_VERSION
from app.core.response import success
from app.db.database import database_status

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check():
    return success(
        {
            "status": "ok",
            "app": APP_NAME,
            "version": APP_VERSION,
            "database": database_status(),
        }
    )
