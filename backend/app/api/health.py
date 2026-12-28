from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.database import check_database

router = APIRouter(prefix="/api/v1", tags=["system"])


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class Readiness(BaseModel):
    status: Literal["ready", "not_ready"]
    database: Literal["connected", "unavailable", "not_configured"]


@router.get("/health")
def health() -> Health:
    return Health()


@router.get(
    "/ready",
    responses={503: {"model": Readiness, "description": "Database is not ready"}},
)
def readiness(request: Request, response: Response) -> Readiness:
    engine = request.app.state.database_engine
    if engine is None:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return Readiness(status="not_ready", database="not_configured")

    try:
        check_database(engine)
    except SQLAlchemyError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return Readiness(status="not_ready", database="unavailable")

    return Readiness(status="ready", database="connected")
