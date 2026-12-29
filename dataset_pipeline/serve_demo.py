"""Entry point riêng cho bản demo cục bộ, chỉ phục vụ giao diện đã build."""
import sys
from pathlib import Path

import uvicorn
from fastapi.staticfiles import StaticFiles

from app.main import app

if __name__ == "__main__":
    assets = Path(__file__).resolve().parents[1] / ".demo/web/dist"
    app.mount("/", StaticFiles(directory=assets, html=True))
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), access_log=False)
