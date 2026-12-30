"""Quy trình cho SMS tự nguyện. Chỉ dùng tại máy, không ghi bản thô."""
import hashlib
import json
import re
import secrets
from collections import Counter
from datetime import date, timedelta

from .grouping import GroupKeys, connected_groups
from .privacy import RESIDUAL, duplicate_key, mask_public_text, normalized_text, significant_text
from .workflow import ANNOTATIONS

VERSION = "field-sms-v1"
WAVE = re.compile(r"[a-z][a-z0-9-]{0,39}")
SLOTS = ("a", "b")
SECTORS = ("finance", "telecom", "commerce", "public", "personal", "other")
CONTEXT = ("recognized", "issuer_confirmed", "issuer_denied", "reported_fraud", "unknown")
# Mã do người phân xử nhập sau khi kiểm tra căn cứ, không phải nhãn tự suy từ SMS.
EVIDENCE = {
    "issuer_denied": "scam",
    "authority_confirmed_fraud": "scam",
    "issuer_confirmed": "legitimate",
    "recipient_confirmed_event": "legitimate",
    "insufficient": "exclude",
    "advertising": "exclude",
}
NOTICE = """VietShield AI · Đóng góp tự nguyện một SMS tiếng Việt do chính bạn nhận.
Bạn có thể từ chối mà không bị ảnh hưởng. Chỉ gửi SMS thật, không gửi tin của
người khác, tin đã đóng góp, mật khẩu, OTP, thông tin nhạy cảm hay dữ liệu có
thể nhận ra người khác. Hãy tự xóa các chi tiết này trước khi nhập.
Chúng tôi xử lý tại máy, lưu bản bạn duyệt, ngày, lĩnh vực, ngữ cảnh xác minh
và hai lượt nhãn để đánh giá mô hình. Không huấn luyện, đưa lên đám mây hay
công bố từng tin. Hai người gán nhãn nhận riêng văn bản đã rà. Điều phối viên
và người phân xử có thể xem hồ sơ riêng. Vẫn có rủi ro nhận diện qua ngữ cảnh.
Hãy giữ mã rút lại. Bạn có thể yêu cầu điều phối viên xóa tin và thu hồi các
bản sao trước hạn. Không thể gỡ riêng một tin khỏi số tổng hợp đã công bố.
Hạn sử dụng và xóa bản riêng, kể cả phiếu gán nhãn, là đầu ngày {until}.
Nếu chưa có cách liên hệ lại với điều phối viên, hãy dừng."""


class FieldError(ValueError):
    """Chỉ dùng thông báo cố định, không chứa dữ liệu bên ngoài."""


def fingerprint(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def new_study(wave, days=30):
    if not WAVE.fullmatch(wave) or days <= 0:
        raise FieldError("Sai mã đợt hoặc thời hạn.")
    today = date.today()
    until = (today + timedelta(days=days)).isoformat()
    return {"wave": wave, "version": VERSION, "started": today.isoformat(), "until": until,
            "notice_sha256": fingerprint(NOTICE.format(until=until)),
            "records": {}, "closed": False, "withdrawals": 0, "privacy_excluded": 0}


def active(study):
    today = date.today().isoformat()
    if (study["version"] != VERSION or not study["started"] <= today < study["until"]
            or study["notice_sha256"] != fingerprint(NOTICE.format(until=study["until"]))):
        raise FieldError("Đợt đã hết hạn hoặc nội dung đồng ý không khớp.")


def masked(text):
    # Chuẩn hóa trước cả khi phát hiện liên kết có ký tự vô hình.
    value = mask_public_text(normalized_text(text))
    if (not 1 <= len(value) <= 2000 or len(significant_text(value).split()) < 2
            or RESIDUAL.search(value) or "@" in value or mask_public_text(value) != value):
        raise FieldError("Tin thiếu nội dung hoặc còn dấu hiệu định danh. Không lưu.")
    return value


def binding(study, row):
    return fingerprint([study["wave"], study["notice_sha256"], row["date"],
                        row["text"], row["sector"], row["context"]])


def register(study, text, sector, context, *, recipient, approved):
    active(study)
    if recipient is not True or approved is not True or study["closed"]:
        raise FieldError("Thiếu đồng ý hoặc đã đóng thu thập.")
    if sector not in SECTORS or context not in CONTEXT or masked(text) != text:
        raise FieldError("Sai thông tin hoặc văn bản chưa che.")
    receipt = secrets.token_hex(16)
    row = {"date": date.today().isoformat(), "sector": sector, "context": context,
           "text": text, "recipient": True, "approved": True, "privacy": "pending"}
    row["consent_sha256"] = binding(study, row)
    study["records"][fingerprint(receipt)] = row
    return receipt


def review(study, key, decision, campaign=""):
    active(study)
    record = study["records"][key]
    if "assignments" in study or record["privacy"] != "pending":
        raise FieldError("Không thể đổi bản đã rà.")
    if decision == "exclude":
        del study["records"][key]
        study["privacy_excluded"] += 1
    elif decision == "approve" and (not campaign or re.fullmatch(r"C[0-9]{3,6}", campaign)):
        record.update(privacy="approved", campaign=campaign)
    else:
        raise FieldError("Sai quyết định rà soát hoặc mã chiến dịch.")


def withdraw(study, receipt):
    key = fingerprint(receipt)
    if key not in study["records"]:
        raise FieldError("Không tìm thấy tin còn lưu với mã này.")
    remove_record(study, key, "withdrawals")


def remove_record(study, key, reason):
    del study["records"][key]
    study[reason] += 1
    # Thu hồi trọn lượt để phiếu cũ không thể dùng lại, kể cả sau khi phân công lại.
    for field in ("assignments", "paired", "decisions", "final_sha256"):
        study.pop(field, None)


def reviewed(study):
    active(study)
    records = study["records"]
    if not records:
        raise FieldError("Không có tin đã duyệt.")
    for row in records.values():
        if (row["recipient"] is not True or row["approved"] is not True
                or row["privacy"] != "approved" or masked(row["text"]) != row["text"]
                or not study["started"] <= row["date"] <= date.today().isoformat()
                or row["consent_sha256"] != binding(study, row)):
            raise FieldError("Thiếu đồng ý, chưa duyệt riêng tư hoặc nội dung đã đổi.")
    return records


def assign(study):
    records = reviewed(study)
    if "assignments" in study:
        raise FieldError("Đợt đã phát phiếu.")
    order = list(records)
    rng = secrets.SystemRandom()
    rng.shuffle(order)
    second = order.copy()
    rng.shuffle(second)
    if len(order) > 1 and order == second:
        second.reverse()
    study["closed"] = True
    study["assignments"] = {
        slot: [[secrets.token_hex(16), key] for key in keys]
        for slot, keys in zip(SLOTS, (order, second), strict=True)
    }


def packet(study, slot):
    records = reviewed(study)
    assignment = study["assignments"][slot]
    if len(assignment) != len(records) or {k for _, k in assignment} != set(records):
        raise FieldError("Danh sách phân công đã thay đổi.")
    return {"version": VERSION, "slot": slot, "until": study["until"],
            "tasks": [{"id": task, "text": records[key]["text"]} for task, key in assignment]}


def check_packet(form):
    if (set(form) != {"version", "slot", "until", "tasks"} or form["version"] != VERSION
            or form["slot"] not in SLOTS or date.fromisoformat(form["until"]) <= date.today()
            or form["until"] != date.fromisoformat(form["until"]).isoformat()
            or not form["tasks"]):
        raise FieldError("Phiếu không hợp lệ hoặc hết hạn.")
    seen = set()
    for task in form["tasks"]:
        if (set(task) != {"id", "text"} or not re.fullmatch("[0-9a-f]{32}", task["id"])
                or task["id"] in seen or masked(task["text"]) != task["text"]):
            raise FieldError("Mẫu trong phiếu không hợp lệ.")
        seen.add(task["id"])
    return seen


def response(form, rater, labels, independent):
    ids = check_packet(form)
    if (not re.fullmatch(r"R[0-9]{3}", rater) or independent is not True
            or set(labels) != ids or not set(labels.values()) <= ANNOTATIONS):
        raise FieldError("Thiếu xác nhận độc lập, sai mã người gán hoặc sai bộ nhãn.")
    return {"rater": rater, "independent": True, "packet_sha256": fingerprint(form), "labels": labels}


def pair(study, answers):
    if "paired" in study or "assignments" not in study or set(answers) != set(SLOTS):
        raise FieldError("Phải nộp hai lượt mới cùng lúc.")
    if answers["a"]["rater"] == answers["b"]["rater"]:
        raise FieldError("Cần hai người gán nhãn khác nhau.")
    pairs = {key: [] for key in reviewed(study)}
    for slot in SLOTS:
        answer = answers[slot]
        expected = response(packet(study, slot), answer["rater"], answer["labels"], answer["independent"])
        if answer != expected:
            raise FieldError("Phiếu đã đổi hoặc không đúng lượt.")
        for task, key in study["assignments"][slot]:
            pairs[key].append(answer["labels"][task])
    study["paired"] = {"raters": [answers[s]["rater"] for s in SLOTS], "votes": pairs,
                       "answers_sha256": fingerprint(answers)}
    study["decisions"] = {}


def votes(study):
    records = reviewed(study)
    if "paired" not in study:
        raise FieldError("Cần đủ hai lượt độc lập trước khi phân xử.")
    paired = study["paired"]
    pairs = paired["votes"]
    if set(pairs) != set(records) or len(set(paired["raters"])) != 2:
        raise FieldError("Sai danh sách cặp nhãn.")
    answers = {}
    for index, slot in enumerate(SLOTS):
        labels = {task: pairs[key][index] for task, key in study["assignments"][slot]}
        answers[slot] = response(packet(study, slot), paired["raters"][index], labels, True)
    if fingerprint(answers) != paired["answers_sha256"]:
        raise FieldError("Phiếu hoặc nhãn gốc đã thay đổi.")
    return pairs


def agreement(pairs):
    """Kappa không trọng số trên ba nhãn, gồm cả uncertain, trước phân xử."""
    n = len(pairs)
    left, right = (Counter(p[i] for p in pairs.values()) for i in (0, 1))
    same = sum(a == b for a, b in pairs.values())
    chance = sum(left[c] * right[c] for c in ANNOTATIONS)
    return {"pairs": n, "exact": same, "fraction": same / n if n else None,
            "disagreements": n - same,
            "uncertain_pairs": sum("uncertain" in p for p in pairs.values()),
            "cohen_kappa": (n * same - chance) / (n * n - chance) if chance != n * n else None}


def check_decision(pair_labels, label, evidence):
    if evidence not in EVIDENCE or EVIDENCE[evidence] != label:
        raise FieldError("Nhãn cuối không có căn cứ tương ứng.")
    a, b = pair_labels
    if a == b != "uncertain" and label not in (a, "exclude"):
        raise FieldError("Bằng chứng trái đồng thuận. Loại tin và kiểm tra lại nguồn.")


def adjudicate(study, key, label, evidence):
    active(study)
    if "paired" not in study:
        raise FieldError("Cần đủ hai lượt độc lập trước khi phân xử.")
    pairs = study["paired"]["votes"]
    check_decision(pairs[key], label, evidence)
    if key in study["decisions"]:
        raise FieldError("Đã ghi phân xử.")
    study["decisions"][key] = {"label": label, "evidence": evidence}


def eligible_groups(study):
    """Giữ toàn bộ thành viên để có thể chặn trùng bắc cầu ở bước khóa."""
    from .adapt_data import plain_template
    from .public_sms import similar_pairs

    pairs = votes(study)
    decisions = study["decisions"]
    if set(decisions) != set(pairs):
        raise FieldError("Phải kiểm tra căn cứ từng tin trước khi xuất.")
    keys = []
    for key, labels in pairs.items():
        decision = decisions[key]
        check_decision(labels, **decision)
        if decision["label"] != "exclude":
            keys.append(key)
    if not keys:
        raise FieldError("Chưa có tin đủ căn cứ.")
    records = study["records"]
    templates = [plain_template(significant_text(records[k]["text"])) for k in keys]
    membership = connected_groups([
        GroupKeys(records[k]["campaign"], template, duplicate_key(records[k]["text"]))
        for k, template in zip(keys, templates, strict=True)
    ], similar_pairs(templates))
    groups = {}
    for key, group in zip(keys, membership, strict=True):
        groups.setdefault(group, []).append(key)
    return groups


def candidates(study):
    """Chỉ tạo ứng viên đánh giá nội bộ. Chưa chứng nhận độc lập với tập cũ."""
    groups = eligible_groups(study)
    records, decisions = study["records"], study["decisions"]
    pairs = study["paired"]["votes"]
    count = sum(map(len, groups.values()))
    rows, sectors = [], Counter()
    for group, members in groups.items():
        if len({decisions[k]["label"] for k in members}) > 1:
            raise FieldError("Cùng nhóm có nhãn mâu thuẫn. Chưa xuất.")
        chosen = min(members, key=lambda k: fingerprint(records[k]["text"]))
        row = records[chosen]
        rows.append({"text": row["text"], "label": decisions[chosen]["label"], "group_id": group})
        sectors[row["sector"]] += 1
    return {"version": VERSION, "wave": study["wave"], "until": study["until"],
            "notice_sha256": study["notice_sha256"],
            "purpose": "local_evaluation_candidates", "colab_allowed": False, "training_allowed": False,
            "prior_overlap_checked": False, "agreement": agreement(pairs),
            "privacy_excluded": study["privacy_excluded"], "withdrawals": study["withdrawals"],
            "excluded_after_review": len(pairs) - count, "redundant": count - len(rows),
            "sectors": dict(sectors), "labels": dict(Counter(r["label"] for r in rows)),
            "rows_sha256": fingerprint(rows), "rows": rows}
