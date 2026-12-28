import argparse
import csv
import sys
from pathlib import Path

from .workflow import freeze_dataset, sanitize


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m dataset_pipeline",
        description="Chuẩn bị dữ liệu tin nhắn cho VietShield AI.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    for command in ("sanitize", "build"):
        sub = subcommands.add_parser(command)
        sub.add_argument("--workspace", type=Path, default=Path("data/private"))
        if command == "build":
            sub.add_argument("--reference", required=True, help="Mã phiên bản dữ liệu.")
            sub.add_argument("--release-root", type=Path, default=Path("data/releases"))
    args = parser.parse_args()

    try:
        if args.command == "sanitize":
            count = sanitize(args.workspace)
            print(f"Đã ghi {count} dòng vào review_queue.csv. Cần rà soát thủ công.")
        else:
            release = freeze_dataset(args.workspace, args.release_root, args.reference)
            print(f"Đã chốt bộ dữ liệu tại {release}.")
    except UnicodeDecodeError:
        print("Lỗi: tệp CSV phải được mã hóa UTF-8.", file=sys.stderr)
        return 1
    except FileExistsError:
        print("Lỗi: đầu ra đã tồn tại. Giữ bản cũ và dùng thư mục hoặc mã phiên bản mới.", file=sys.stderr)
        return 1
    except (OSError, csv.Error, ValueError) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    # Windows can use a legacy code page when CLI output is redirected.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
