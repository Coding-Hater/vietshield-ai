"""Điều phối đợt SMS tự nguyện tại máy. Chạy python -m dataset_pipeline.field --help."""
import argparse
import getpass
import json
import os
import sys
import warnings
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from . import field_sms as sms

ROOT = Path(__file__).resolve().parents[1] / "data/private/field"
STATE = "study.vsms.json"
OUTPUT = "candidates.vsms.json"
LOCK = "evaluation-lock.vsms.json"
RESULT = "evaluation-result.vsms.json"
DERIVED = (OUTPUT, LOCK, RESULT, "a.vsms.json", "b.vsms.json", "a.answers.vsms.json", "b.answers.vsms.json")


def read(path):
    if path.is_symlink():
        raise sms.FieldError("Không đọc liên kết tệp.")
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique_keys)


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise sms.FieldError("Khóa JSON trùng.")
    return obj


def save(path, payload, *, replace=False):
    if not replace and path.exists():
        raise FileExistsError
    temp = path.with_suffix(".tmp")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as stream:
            json.dump(payload, stream, ensure_ascii=False, allow_nan=False, indent=2)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def private_terminal():
    if not all(stream.isatty() for stream in (sys.stdin, sys.stdout, sys.stderr)):
        raise sms.FieldError("Cần terminal riêng tư. Không chuyển hướng hoặc ghi phiên làm việc.")


def hidden(prompt):
    # Tránh fallback đọc có hiển thị khi terminal không tắt được echo.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return getpass.getpass(prompt)


def choose(prompt, options):
    print(prompt, " / ".join(options))
    while True:
        answer = input("> ").strip()
        if answer in options:
            return answer
        print("Chọn một mã trong danh sách. Ctrl+C để hủy.")


def collect(study):
    sms.active(study)
    if study["closed"]:
        raise sms.FieldError("Đã đóng thu thập.")
    print(sms.NOTICE.format(until=study["until"]))
    if input("Tôi là người nhận SMS và tự nguyện tham gia. Gõ DONG Y để tiếp tục\n> ") != "DONG Y":
        return None
    text = sms.masked(hidden("Nhập một SMS đã tự che chi tiết riêng tư, một dòng, không hiện chữ\n> "))
    print("Bản sẽ lưu sau khi bạn duyệt\n", text)
    print("Nếu còn tên, địa chỉ, số, chi tiết riêng tư hoặc bị thiếu nội dung, hãy hủy bằng Ctrl+C.")
    if input("Tôi đã rà và bản này không còn thông tin nhận dạng. Gõ DA RA\n> ") != "DA RA":
        return None
    sector = choose("Lĩnh vực, lần lượt là tài chính, viễn thông, mua bán, công, cá nhân, khác",
                    sms.SECTORS)
    print("Ngữ cảnh theo bạn biết, không cần bấm liên kết hay gọi số trong tin.")
    context = choose("Nhận ra sự việc, bên gửi xác nhận, bên gửi bác bỏ, đã báo lừa đảo, chưa rõ",
                     sms.CONTEXT)
    if input("Đồng ý lưu bản đã che và hai lựa chọn trên? Gõ LUU để xác nhận\n> ") != "LUU":
        return None
    return sms.register(study, text, sector, context, recipient=True, approved=True)


def annotate(path):
    private_terminal()
    form = read(path)
    sms.check_packet(form)
    target = path.with_name(form["slot"] + ".answers.vsms.json")
    if target.exists():
        raise FileExistsError
    rater = input("Mã người gán nhãn R và ba chữ số, không dùng thông tin cá nhân\n> ").strip()
    print("Đánh giá từng tin một mình. Không mở liên kết, không dùng AI hay hỏi người còn lại.")
    print("scam khi có dấu hiệu trục lợi rõ, legitimate khi có căn cứ hợp lệ.")
    print("Thiếu ngữ cảnh, chỉ có quảng cáo hoặc chưa chắc thì chọn uncertain.")
    labels = {}
    for i, item in enumerate(form["tasks"], 1):
        print(f'{i}/{len(form["tasks"])}', item["text"])
        labels[item["id"]] = choose("Nhãn", sorted(sms.ANNOTATIONS))
    independent = input("Tôi đã gán độc lập. Gõ DOC LAP để nộp\n> ") == "DOC LAP"
    result = sms.response(form, rater, labels, independent)
    save(target, result)
    print("Chỉ trả tệp", target.name, "cho điều phối viên. Xóa bản sao khi được xác nhận.")


def clean(folder, names):
    # Chỉ xóa tệp của công cụ trong thư mục đợt được chỉ định.
    for name in names:
        path = folder / name
        path.unlink(missing_ok=True)
        path.with_suffix(".tmp").unlink(missing_ok=True)


@contextmanager
def exclusive(folder):
    lock = folder / ".field-lock"
    lock.touch(exist_ok=False)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def persist(folder, study):
    save(folder / STATE, {"study": study, "sha256": sms.fingerprint(study)}, replace=True)


def load_study(folder):
    obj = read(folder / STATE)
    study = obj["study"]
    if study["wave"] != folder.name or sms.fingerprint(study) != obj["sha256"]:
        raise sms.FieldError("Hồ sơ đã bị thay đổi ngoài công cụ.")
    return study


def review_all(folder, study):
    print("Rà từng tin. Chọn exclude nếu còn tên, địa chỉ, mã riêng, liên kết hoặc ngữ cảnh nhận diện.")
    for key, row in list(study["records"].items()):
        if row["privacy"] != "pending":
            continue
        print(row["text"])
        answer = choose("Quyết định", ("approve", "exclude"))
        campaign = input("Mã nhóm C và 3–6 chữ số hoặc Enter nếu chưa biết\n> ") if answer == "approve" else ""
        sms.review(study, key, answer, campaign)
        persist(folder, study)


def resolve_all(folder, study):
    pairs = sms.votes(study)
    print("Đối chiếu căn cứ thực tế. Ngữ cảnh tự khai chỉ là gợi ý.")
    print("Nếu phát hiện dữ liệu riêng, chọn remove để thu hồi lượt và xóa tin.")
    for key, labels in pairs.items():
        if key in study["decisions"]:
            continue
        record = study["records"][key]
        print(record["text"], "\nHai nhãn", *labels, "\nNgữ cảnh", record["context"])
        label = choose("Quyết định", ("legitimate", "scam", "exclude", "remove"))
        if label == "remove":
            clean(folder, DERIVED)
            sms.remove_record(study, key, "privacy_excluded")
            persist(folder, study)
            print("Đã hủy lượt. Thu hồi bản sao và phát phiếu mới cho các tin còn lại.")
            return
        codes = [code for code, verdict in sms.EVIDENCE.items() if label == verdict]
        sms.adjudicate(study, key, label, choose("Căn cứ đã kiểm tra", codes))
        persist(folder, study)


def run(folder, action, expected=None):
    study = load_study(folder)
    if date.today().isoformat() >= study["until"]:
        clean(folder, (*DERIVED, STATE))
        print("Đã xóa hồ sơ hết hạn tại máy. Xác nhận thu hồi mọi bản sao đã chuyển.")
        return
    if action == "withdraw":
        private_terminal()
        sms.withdraw(study, hidden("Mã rút lại\n> ").strip())
        clean(folder, DERIVED)
        persist(folder, study)
        print("Đã xóa tại máy và hủy lượt. Thu hồi các bản sao trước khi phát phiếu mới.")
        return
    sms.active(study)
    if action == "close":
        study["closed"] = True
        persist(folder, study)
        print("Đã dừng nhận SMS. Vẫn có thể rút lại tin đã đóng góp.")
        return
    if action in ("lock", "evaluate"):
        from .field_eval import execute
        execute(folder, study, action, expected)
        return
    if action == "status":
        if "final_sha256" in study:
            expected = study["final_sha256"]
            if (sms.fingerprint(read(folder / OUTPUT)) != expected
                    or sms.fingerprint(sms.candidates(study)) != expected):
                raise sms.FieldError("Bản xuất không khớp hồ sơ đã chốt.")
        print("Hạn", study["until"], "· còn lưu", len(study["records"]),
              "· chờ rà", sum(r["privacy"] == "pending" for r in study["records"].values()),
              "· đóng nhận", study["closed"],
              "· đã phát", "assignments" in study, "· đã ghép", "paired" in study,
              "· đã kiểm tra căn cứ", len(study.get("decisions", {})),
              "· đã xuất", "final_sha256" in study)
        if "paired" in study:
            print("Đồng thuận trước phân xử", json.dumps(sms.agreement(sms.votes(study))))
        return
    if action in ("collect", "review", "resolve"):
        private_terminal()
    if action == "collect":
        receipt = collect(study)
        if receipt:
            sms.active(study)
            persist(folder, study)
            print("Đã lưu. Giữ riêng mã đợt và mã rút lại", study["wave"], receipt)
        else:
            print("Đã hủy. Không lưu tin.")
    elif action == "review":
        review_all(folder, study)
    elif action == "assign":
        sms.assign(study)
        if any((folder / name).exists() for name in DERIVED):
            raise FileExistsError
        try:
            for slot in sms.SLOTS:
                save(folder / f"{slot}.vsms.json", sms.packet(study, slot))
            persist(folder, study)
        except BaseException:
            clean(folder, ("a.vsms.json", "b.vsms.json"))
            raise
        print("Đã tạo hai phiếu. Chuyển riêng từng phiếu cho hai người khác nhau.")
    elif action == "pair":
        answers = {s: read(folder / f"{s}.answers.vsms.json") for s in sms.SLOTS}
        sms.pair(study, answers)
        persist(folder, study)
        print("Đã ghép đủ hai lượt. Số cặp", len(sms.votes(study)))
    elif action == "resolve":
        resolve_all(folder, study)
    elif action == "export":
        if "final_sha256" in study:
            raise FileExistsError
        bundle = sms.candidates(study)
        save(folder / OUTPUT, bundle)
        study["final_sha256"] = sms.fingerprint(bundle)
        persist(folder, study)
        print("Số nhóm ứng viên", len(bundle["rows"]), "· chưa kiểm tra trùng với nguồn cũ.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="SMS tự nguyện · đánh giá cục bộ")
    commands = parser.add_subparsers(dest="action", required=True)
    for action, help_text in (
        ("init", "Tạo đợt"), ("status", "Xem tiến độ hoặc dọn hồ sơ hết hạn"),
        ("close", "Dừng thu thập, không mở lại đợt"),
        ("collect", "Người nhận đóng góp một SMS"), ("withdraw", "Rút lại bằng mã riêng"),
        ("review", "Duyệt riêng tư"), ("assign", "Phát hai phiếu độc lập"),
        ("pair", "Ghép hai tệp trả lời"), ("resolve", "Đối chiếu bằng chứng và phân xử"),
        ("export", "Chốt ứng viên đánh giá cục bộ"),
        ("lock", "Lọc trùng và khóa tập cùng cấu hình mô hình"),
        ("evaluate", "Chấm một lần theo SHA-256 đã ghi trước"),
    ):
        cmd = commands.add_parser(action, help=help_text)
        cmd.add_argument("wave", help="Mã đợt, chữ thường ASCII, số và dấu gạch ngang")
        if action == "init":
            cmd.add_argument("--days", type=int, default=30)
        if action == "evaluate":
            cmd.add_argument("sha256")
    commands.add_parser("label", help="Gán nhãn một phiếu trên máy riêng").add_argument("packet", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "label":
            annotate(args.packet)
        else:
            if not sms.WAVE.fullmatch(args.wave):
                raise sms.FieldError("Sai mã đợt.")
            folder = ROOT / args.wave
            if folder.resolve() != folder.absolute():
                raise sms.FieldError("Thư mục riêng phải nằm tại chỗ.")
            if args.action == "init":
                study = sms.new_study(args.wave, args.days)
                folder.mkdir(mode=0o700, parents=True)
                persist(folder, study)
                print("Đã tạo đợt. Hạn sử dụng đến trước ngày", study["until"])
            else:
                with exclusive(folder):
                    run(folder, args.action, getattr(args, "sha256", None))
    except (EOFError, KeyboardInterrupt):
        print("Dừng thao tác. Các bước đã lưu trước đó vẫn được giữ.", file=sys.stderr)
        return 1
    except FileExistsError:
        print("Tệp đã tồn tại hoặc có phiên điều phối đang chạy. Không ghi đè.", file=sys.stderr)
        return 1
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, IndexError,
            AttributeError, OverflowError, getpass.GetPassWarning):
        print("Không đọc hoặc ghi được hồ sơ. Kiểm tra quyền, thứ tự bước và định dạng.", file=sys.stderr)
        return 1
    except sms.FieldError as error:
        print(error, file=sys.stderr)
        return 1
    except ValueError:
        print("Hồ sơ hoặc phiếu không hợp lệ.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
