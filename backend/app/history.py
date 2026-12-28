import hashlib
import re
import secrets
from contextlib import contextmanager
from uuid import uuid4

from fastapi import HTTPException, Request, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

COOKIE = "vs_history"
HEADERS = {"Cache-Control": "no-store"}
WINDOW = "created_at > now() - interval '30 days'"


@contextmanager
def transaction(engine):
    if engine is None:
        raise HTTPException(503, "Chưa cấu hình PostgreSQL.", headers=HEADERS)
    try:
        with engine.begin() as db:
            yield db
    except SQLAlchemyError:
        raise HTTPException(503, "Chưa kết nối được kho lịch sử. Kiểm tra PostgreSQL và migration.",
                            headers=HEADERS) from None


def purge(engine):
    with transaction(engine) as db:
        db.execute(text(f"DELETE FROM analysis_runs WHERE NOT ({WINDOW})"))


def owner(request: Request):
    token = request.cookies.get(COOKIE, "")
    if not re.fullmatch("[a-f0-9]{64}", token):
        raise HTTPException(401, "Trình duyệt chưa có khóa lịch sử.", headers=HEADERS)
    return fingerprint(token)


def fingerprint(token):
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def record(request: Request, response: Response, kind, result):
    if request.headers.get("X-Save-History") != "1":
        return "off"
    token = request.cookies.get(COOKIE, "")
    if not re.fullmatch("[a-f0-9]{64}", token):
        token = secrets.token_hex(32)
    values = dict(id=uuid4(), owner=fingerprint(token), kind=kind, risk=result.risk,
                  policy=result.version if kind == "url" else result.risk_policy,
                  model_version=getattr(result, "model_version", None),
                  rule_version=getattr(result, "version", None),
                  label=getattr(result, "label", None), score=getattr(result, "score", None))
    try:
        with transaction(request.app.state.database_engine) as db:
            db.execute(text("""
                INSERT INTO analysis_runs (id, owner, kind, risk, model_version, rule_version, label, score, risk_policy)
                VALUES (:id, :owner, :kind, :risk, :model_version, :rule_version, :label, :score, :policy)
            """), values)
    except HTTPException:
        return "unavailable"
    response.set_cookie(COOKIE, token, max_age=30 * 86400, path="/api/v1", httponly=True,
                        samesite="strict", secure=request.url.scheme == "https")
    return "saved"
