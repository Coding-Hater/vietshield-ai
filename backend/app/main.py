from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.health import router as health_router
from app.api.messages import router as messages_router
from app.database import create_database_engine, database_url
from app.message_model import load_message_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    url = database_url()
    engine = create_database_engine(url) if url else None
    app.state.database_engine = engine
    try:
        app.state.message_model = load_message_model()
        yield
    finally:
        if engine is not None:
            engine.dispose()


app = FastAPI(title="VietShield AI", version="0.2.0", lifespan=lifespan)
app.include_router(health_router)
app.include_router(messages_router)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    # FastAPI's default validation body may echo the submitted message.
    details = [
        {key: value for key, value in item.items() if key in ("loc", "type", "msg")}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details}, headers={"Cache-Control": "no-store"})
