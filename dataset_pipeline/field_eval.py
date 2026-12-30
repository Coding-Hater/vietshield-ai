"""Khóa và chấm đợt SMS tự nguyện đầu tiên. Không lưu thêm bản sao SMS."""
import json
import os
from collections import Counter
from zipfile import ZipFile

from . import field, field_sms as sms, multiseed as ms, reported_sms as prior
from .adapt_data import digest, encode
from .external_sms import EXTERNAL, PACKS
from .privacy import mask_public_text
from .sms_extension import PILOT_LOCK, TRANSCRIPTS

BLOCKLIST = "5c24abf3b3b4d48b048be9e538350b47b7d81efd161a57e5c67d6d34cdafd2e3"
ARCHIVES = (
    (prior.TRANSCRIPTS, "bede20e19bd3fc65f455eac4f98fe22bfc5de09c83de2ea409744829fdff773e"),
    (TRANSCRIPTS, "82fb8511512e7ccf5f622e5a76888d9ecf592bdffea16f45ef457640a0739ce4"),
)


def references():
    texts, counts = prior.reference_messages()
    hashes = {"original": prior.SOURCE_SHA256, **{name: info[2] for name, info in PACKS.items()}}
    for path, expected in ARCHIVES:
        messages = ms.public_json(path)
        if digest(encode(messages)) != expected:
            raise sms.FieldError("Sai mã băm bản chép cũ.")
        counts[path.parent.name] = len(messages)
        hashes[path.parent.name] = expected
        texts.extend(mask_public_text(t) for t in messages.values())
    # Chỉ chặn trùng. Không dùng nhãn của gói này, không lấy bản ghi URL/domain.
    with ZipFile(EXTERNAL / "scamshield-vn-vietnamese-scam-and-phishing-detection/source.zip") as z:
        with z.open("scamshield_vn_public.jsonl") as stream:
            payload = stream.read(64 * 1024 * 1024)
    if digest(payload) != BLOCKLIST:
        raise sms.FieldError("Sai mã băm danh sách chặn bổ sung.")
    messages = [r["text_sanitized"] for r in map(json.loads, payload.splitlines())
                if r["record_type"] == "message"]
    texts.extend(mask_public_text(t) for t in messages)
    counts["scamshield_block_only"] = len(messages)
    hashes["scamshield_block_only"] = BLOCKLIST
    return texts, {"counts": counts, "sha256": hashes}


def screen(study, references):
    # Duyệt cả các thành viên bị gộp khi export. Một cạnh chạm nguồn cũ loại cả nhóm.
    transcripts, catalog = {}, []
    for group, members in sms.eligible_groups(study).items():
        for key in members:
            code = str(len(catalog))
            transcripts[code] = study["records"][key]["text"]
            catalog.append({"id": code, "label": study["decisions"][key]["label"],
                            "grade": "field", "group": group})
    rows, decisions = prior.screen(catalog, transcripts, references, extension=True)
    if {row["label"] for row in rows} != set(ms.LABELS):
        raise sms.FieldError("Sau lọc cần cả hai lớp. Không khóa hoặc chấm tập thiếu lớp.")
    return rows, dict(Counter(decisions.values()))


def prepare(folder, study):
    if "final_sha256" not in study:
        raise sms.FieldError("Cần thu thập, duyệt, ghép hai lượt, phân xử và export trước khi khóa.")
    bundle = sms.candidates(study)
    if (sms.fingerprint(bundle) != study["final_sha256"]
            or field.read(folder / field.OUTPUT) != bundle):
        raise sms.FieldError("Ứng viên đã đổi.")
    selections = ms.check_selections()
    ms.verify_lock(PILOT_LOCK, selections)
    texts, sources = references()
    rows, decisions = screen(study, texts)
    lock = {
        "protocol": "field-evaluation-v1", "until": study["until"],
        "study_sha256": sms.fingerprint(study), "candidates_sha256": study["final_sha256"],
        "models_sha256": PILOT_LOCK, "references": sources, "counts": decisions,
        "groups": len(rows), "labels": dict(Counter(r["label"] for r in rows)),
        "rows_sha256": digest(encode(rows)), "cutoff": .5, "seeds": list(ms.SEEDS),
        "bootstrap_seed": ms.SEED, "bootstrap_repeats": ms.adapt.REPEATS,
    }
    return lock, rows, selections


def execute(folder, study, action, expected):
    os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"
    path = folder / field.LOCK
    if (folder / field.RESULT).exists() or (action == "lock" and path.exists()):
        raise FileExistsError
    if action == "evaluate" and sms.fingerprint(field.read(path)) != expected:
        raise sms.FieldError("Sai SHA-256 của khóa đã lưu.")
    lock, rows, selections = prepare(folder, study)
    sms.active(study)
    if action == "lock":
        field.save(path, lock)
        print("SHA-256", sms.fingerprint(lock), lock["counts"], lock["labels"])
        return
    if sms.fingerprint(lock) != expected or field.read(path) != lock:
        raise sms.FieldError("Hồ sơ, nguồn hoặc tập sau lọc khác khóa.")

    def checked():
        current = field.load_study(folder)
        sms.active(current)
        if current != study or digest(encode(rows)) != lock["rows_sha256"]:
            raise sms.FieldError("Tập đã thay đổi.")
        return rows

    rows, linear, pho, zeros = ms.predict_checked(selections, checked)
    result = {"lock_sha256": expected, "groups": len(rows), "labels": lock["labels"],
              "linear": {**ms.compare(rows, linear), "zero_vectors": zeros},
              "phobert": ms.compare(rows, pho)}
    checked()
    field.save(folder / field.RESULT, result)
    print("Đã lưu thống kê ghép cặp tại", field.RESULT)


if __name__ == "__main__":
    # Chỉ kiểm tra điều kiện trước đợt, không đọc tin đóng góp hoặc gọi mô hình dự đoán.
    selections = ms.check_selections()
    ms.verify_lock(PILOT_LOCK, selections)
    texts, sources = references()
    print("Nguồn đối chiếu", sources["counts"], "Tổng", len(texts))
    for seed, item in selections.items():
        original = ms.adapt.v2_checkpoint(seed)
        ms.adapt.selected_checkpoint(ms.run_dir(seed), item["phobert"], original)
        ms.adapt.restore_linear(item)
    print("Đã kiểm tra các lựa chọn và tái dựng TF-IDF", ms.SEEDS)
