import asyncio
import logging
import os
from pathlib import Path
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.health import router as health_router
from app.api.messages import router as messages_router
from app.api.ocr import router as ocr_router
from app.api.urls import router as urls_router
from app.database import create_database_engine, database_url
from app.message_model import BASELINE_V2, BILINGUAL, MODEL_VERSION, MessageModel, load_message_model
from app.api.workspace import router as workspace_router
from app.history import purge
from app.registry import PHOBERT, PHOBERT_V2, RELEASES, PhoBERT


async def cleanup(engine):
    while True:
        try:
            await asyncio.to_thread(purge, engine)
        except HTTPException:
            logging.getLogger(__name__).warning("History cleanup unavailable")
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(app: FastAPI):
    source = os.getenv("VIETSHIELD_DEMO_SOURCE")
    app.state.refit = bool(source)
    if source:
        from dataset_pipeline.demo import fit_baseline
        baseline = MessageModel(fit_baseline(Path(source), RELEASES[BASELINE_V2]))
    else:
        baseline = load_message_model(BASELINE_V2)

    url = database_url()
    engine = create_database_engine(url) if url else None
    app.state.database_engine = engine
    app.state.models = {
        MODEL_VERSION: None if source else load_message_model(),
        BASELINE_V2: baseline,
        BILINGUAL: None if source else load_message_model(BILINGUAL),
        PHOBERT: None if source else PhoBERT(),
        PHOBERT_V2: None if source else PhoBERT(PHOBERT_V2),
    }
    app.state.default_version = BASELINE_V2 if app.state.models[BASELINE_V2] is not None else MODEL_VERSION
    task = asyncio.create_task(cleanup(engine)) if engine is not None else None
    try:
        yield
    finally:
        for model in app.state.models.values():
            if isinstance(model, PhoBERT):
                model.stop()
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        if engine is not None:
            engine.dispose()


app = FastAPI(title="VietShield AI", version="1.0.0", lifespan=lifespan)
app.include_router(health_router)
app.include_router(messages_router)
app.include_router(urls_router)
app.include_router(ocr_router)
app.include_router(workspace_router)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    # FastAPI's default validation body may echo the submitted message.
    details = [
        {key: value for key, value in item.items() if key in ("loc", "type", "msg")}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details}, headers={"Cache-Control": "no-store"})
