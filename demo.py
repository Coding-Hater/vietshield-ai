"""Khởi chạy demo SMS từ bản clone sạch, không cần cài thư viện Python."""
import argparse
import hashlib
import os
import shutil
import subprocess
import venv
from pathlib import Path
from urllib.request import urlopen

from dataset_pipeline.sms_source import SOURCE_REVISION, SOURCE_SHA256, SOURCE_URL

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "data/external" / f"vietnamese-sms-{SOURCE_REVISION}" / "full_dataset.csv"
BUILD = ROOT / ".demo"
DOWNLOAD = f"{SOURCE_URL}/resolve/{SOURCE_REVISION}/full_dataset.csv"
LIMIT = 5_000_000


def ensure_source(path: Path, download: bool):
    exists = path.exists()
    if not exists and not download:
        raise ValueError("Thiếu full_dataset.csv. Dùng --download để tải nguồn CC BY 4.0.")
    # Chỉ tải bản dữ liệu chỉ định sẵn. Không truy cập liên kết trong SMS.
    with (path.open("rb") if exists else urlopen(DOWNLOAD, timeout=60)) as stream:
        payload = stream.read(LIMIT + 1)
    if len(payload) > LIMIT or hashlib.sha256(payload).hexdigest() != SOURCE_SHA256:
        raise ValueError("Sai SHA-256 nguồn SMS. Dừng trước khi khởi động, giữ nguyên tệp cũ.")
    if not exists:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as file:
            file.write(payload)


def fingerprint(web):
    """Khóa đầu vào và bản build để tránh trình chiếu nhầm giao diện cũ."""
    digest = hashlib.sha256()
    paths = [ROOT / "backend/requirements.txt"]
    frontend = ROOT / "frontend"
    paths.extend(frontend / name for name in WEB_FILES)
    for folder in (frontend / "src", frontend / "public", web / "dist"):
        paths.extend(p for p in folder.rglob("*") if p.is_file())
    for path in sorted(paths):
        digest.update(path.relative_to(ROOT).as_posix().encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


WEB_FILES = ("package.json", "package-lock.json", "vite.config.ts", "tsconfig.json", "index.html")


def prepare(runtime, python, web):
    npm = shutil.which("npm")
    if not npm:
        raise ValueError("Cần cài Node.js 24 và npm.")
    if not python.is_file():
        venv.create(runtime, with_pip=True)
    subprocess.run([python, "-m", "pip", "install", "--disable-pip-version-check",
                    "-r", ROOT / "backend/requirements.txt"], check=True)
    # Không thay node_modules hoặc dist của người đang phát triển giao diện.
    web.mkdir(parents=True, exist_ok=True)
    for name in WEB_FILES:
        shutil.copy2(ROOT / "frontend" / name, web / name)
    for folder in ("src", "public"):
        shutil.copytree(ROOT / "frontend" / folder, web / folder, dirs_exist_ok=True)
    subprocess.run([npm, "ci", "--no-audit", "--no-fund"], cwd=web, check=True)
    subprocess.run([npm, "run", "build"], cwd=web, check=True)
    (BUILD / "prepared.sha256").write_text(fingerprint(web), encoding="ascii")


def start_local(port, offline=False, check=False):
    runtime = BUILD / "python"
    python = runtime / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    web = BUILD / "web"
    if not offline and not check:
        prepare(runtime, python, web)
    stamp = BUILD / "prepared.sha256"
    if not (python.is_file() and (web / "dist/index.html").is_file() and stamp.is_file()
            and stamp.read_text("ascii") == fingerprint(web)):
        raise ValueError("Chưa chuẩn bị hoặc bản build đã thay đổi. Chạy python demo.py --download.")
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("POSTGRES_", "VIETSHIELD_"))}
    env.update(PYTHONPATH=os.pathsep.join([str(ROOT), str(ROOT / "backend")]),
               VIETSHIELD_DEMO_SOURCE=str(SOURCE), OPENBLAS_NUM_THREADS="2", OMP_NUM_THREADS="2")
    if check:
        subprocess.run([python, "-m", "pip", "check"], check=True, env=env)
    subprocess.run([python, "-m", "dataset_pipeline.serve_demo", "check" if check else str(port)],
                   cwd=ROOT, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--download", action="store_true", help="Cho phép tải CSV còn thiếu")
    modes.add_argument("--offline", action="store_true", help="Dùng bản đã chuẩn bị, không tải lại")
    modes.add_argument("--check", action="store_true", help="Kiểm tra môi trường và chạy thử mô hình")
    parser.add_argument("--port", type=int, default=18080)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Cổng phải từ 1 đến 65535.")
    ensure_source(SOURCE, args.download)
    start_local(args.port, args.offline, args.check)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from None
