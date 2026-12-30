"""Entry point riêng cho bản demo cục bộ, chỉ phục vụ giao diện đã build."""
import asyncio
import sys
from pathlib import Path

import uvicorn
from fastapi.staticfiles import StaticFiles

from app.main import app
from app.message_model import BASELINE_V2


async def check():
    async with app.router.lifespan_context(app):
        if not app.state.refit or app.state.database_engine is not None:
            raise RuntimeError("Sai cấu hình demo")
        app.state.models[BASELINE_V2].predict("Phân tích tin nhắn")
        print("OK · CSV, React, FastAPI, TF-IDF v2")

if __name__ == "__main__":
    if sys.argv[1] == "check":
        asyncio.run(check())
        sys.exit(0)
    assets = Path(__file__).resolve().parents[1] / ".demo/web/dist"
    app.mount("/", StaticFiles(directory=assets, html=True))
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), access_log=False)
