from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import text

from app.history import HEADERS, WINDOW, owner, transaction
from app.registry import RELEASES, PhoBERT, resolve_model


def no_store(response: Response):
    response.headers.update(HEADERS)


router = APIRouter(prefix="/api/v1", tags=["workspace"], dependencies=[Depends(no_store)])
FILTER = f"owner=:owner AND {WINDOW}"


@router.get("/history")
def history(request: Request, page: int = Query(1, ge=1, le=1000000),
            size: int = Query(10, ge=1, le=50), key: str = Depends(owner)):
    with transaction(request.app.state.database_engine) as db:
        rows = db.execute(text(f"""
            SELECT id, created_at, kind, risk, risk_policy, label, score,
                   coalesce(model_version, rule_version) AS version
            FROM analysis_runs WHERE {FILTER}
            ORDER BY created_at DESC, id DESC LIMIT :limit OFFSET :offset
        """), dict(owner=key, limit=size + 1, offset=(page - 1) * size)).mappings().all()
    return {"items": [dict(row) for row in rows[:size]], "has_more": len(rows) > size}


@router.delete("/history/{run_id}", status_code=204)
def remove(request: Request, run_id: UUID, key: str = Depends(owner)):
    with transaction(request.app.state.database_engine) as db:
        result = db.execute(text(f"DELETE FROM analysis_runs WHERE {FILTER} AND id=:id"),
                            dict(owner=key, id=run_id))
        if not result.rowcount:
            raise HTTPException(404, "Không tìm thấy bản ghi.", headers=HEADERS)


@router.get("/dashboard")
def dashboard(request: Request, days: int = Query(7, ge=1, le=30), key: str = Depends(owner)):
    with transaction(request.app.state.database_engine) as db:
        rows = db.execute(text(f"""
            SELECT (created_at AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS day,
                   kind, risk, count(*) AS count
            FROM analysis_runs WHERE {FILTER}
              AND created_at >= ((now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date - (:days - 1))::timestamp
                  AT TIME ZONE 'Asia/Ho_Chi_Minh'
            GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
        """), dict(owner=key, days=days)).mappings().all()
    return {"total": sum(row["count"] for row in rows),
            "groups": [dict(row) for row in rows]}


def selected(request):
    if getattr(request.app.state, "refit", False):
        return request.app.state.default_version
    return request.cookies.get("vs_model", request.app.state.default_version)


def configured(model):
    return model.configured() if isinstance(model, PhoBERT) else model is not None


@router.get("/ready/sms")
def sms_readiness(request: Request, response: Response):
    state = request.app.state
    version = selected(request)
    model = resolve_model(state, version)
    ready = model.ready() if isinstance(model, PhoBERT) else model is not None
    if not ready:
        response.status_code = 503
    return {
        "status": "ready" if ready else "not_ready",
        "model_version": version if version in RELEASES else None,
        "source": ("refit" if getattr(state, "refit", False) and version == state.default_version
                   else "artifact") if ready else None,
    }


@router.get("/models")
def models(request: Request):
    state = request.app.state
    reports = RELEASES
    if state.database_engine is not None:
        with transaction(state.database_engine) as db:
            reports = {row.version: row.report for row in db.execute(text(
                "SELECT version, report FROM model_versions ORDER BY version"
            ))}
    return {"selected": selected(request), "refit": state.refit, "items": [
        {"version": version, **report, "configured": configured(resolve_model(state, version))}
        for version, report in reports.items() if report == RELEASES.get(version)
    ]}


@router.post("/models/{version}/select")
def choose(version: str, request: Request, response: Response):
    if request.headers.get("X-VietShield") != "1":
        raise HTTPException(403, "Thiếu xác nhận chuyển mô hình.", headers=HEADERS)
    if version not in RELEASES:
        raise HTTPException(404, "Không có phiên bản này.", headers=HEADERS)
    model = resolve_model(request.app.state, version)
    try:
        if model is None:
            raise RuntimeError
        if isinstance(model, PhoBERT):
            model.run()
    except RuntimeError:
        raise HTTPException(503, "Không nạp được phiên bản đã xác minh.", headers=HEADERS) from None
    response.set_cookie("vs_model", version, path="/api/v1", httponly=True,
                        samesite="strict", secure=request.url.scheme == "https")
    return {"selected": version}
