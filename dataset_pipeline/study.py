"""Tổng hợp kết quả thật sau khi đã chạy toàn bộ seed định trước."""
import json
from statistics import mean, stdev

from .diagnostics import ART, DATA, ROOT
from .experiment_data import metric_summary

SEEDS = (17, 42, 73)
MODELS = ("baseline", "phobert")
DOCS = ROOT / "docs"


def aggregate(device="cpu"):
    path = "diagnostics-v2.json" if device == "cpu" else "diagnostics-v2-cuda.json"
    data = json.loads((ART / path).read_text("utf8"))
    if data.setdefault("phobert_device", "cpu") != device:
        raise ValueError("Sai thiết bị chẩn đoán.")
    reference = json.loads((DOCS / "RECHECK_V2.json").read_text("utf8"))
    if data["dataset_sha256"] != reference["dataset_sha256"] or data["seed"] != 42:
        raise ValueError("Sai bản chẩn đoán.")
    for model in MODELS:
        runs = []
        for seed in SEEDS:
            version = f"{DATA}-{model}"
            directory = ART / (version if seed == 42 else f"v2-{model}-{seed}")
            report = json.loads((directory / f"{model}_metrics.json").read_text("utf8"))
            config = report.get("training", report)
            if (config["seed"] != seed or report["dataset_reference"] != DATA
                    or report["dataset_sha256"] != data["dataset_sha256"]):
                raise ValueError("Sai seed hoặc bản chia.")
            if seed == 42 and report["test"]["confusion_matrix"] != reference[version]["confusion_matrix"]:
                raise ValueError("Sai ma trận đối chứng.")
            choice = report["best_epoch"] if model == "phobert" else report["configuration"]["C"]
            runs.append(dict(seed=seed, selected=choice, **metric_summary(report["test"])))
        data[model]["runs"] = runs
        data[model]["summary"] = {}
        for key in ("macro_f1", "accuracy", "positive_recall", "positive_precision"):
            values = [row[key] for row in runs]
            data[model]["summary"][key] = dict(mean=mean(values), sd=stdev(values))
    return data


def diagram(data):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 465">',
           '<rect width="860" height="465" fill="white"/>',
           '<g font-family="Arial,sans-serif" fill="#17344a" font-size="14">',
           '<text x="30" y="31" font-weight="bold" font-size="20">Độ tin cậy của điểm dự đoán · 454 SMS test · v2, seed 42</text>',
           '<text x="30" y="57">Trục dọc là tỷ lệ dương thực tế. Vòng tròn lớn hơn tương ứng với nhiều tin hơn.</text>']
    for i, name in enumerate(MODELS):
        left = 65 + 420*i
        cal = data[name]["calibration"]
        title = ("TF-IDF", "PhoBERT")[i]
        svg.append(f'<text x="{left}" y="90" font-weight="bold">{title}   ·   ECE {cal["ece"]:.4f}   ·   Brier {cal["brier"]:.4f}</text>')
        for t in range(0, 101, 25):
            x, y = left+t*3, 405-t*3
            svg.append(f'<path d="M{x} 105V405 M{left} {y}h300" stroke="#dae3ea"/>')
            svg.append(f'<text x="{x}" y="425" text-anchor="middle">{t}%</text>')
            svg.append(f'<text x="{left-8}" y="{y+5}" text-anchor="end">{t}%</text>')
        svg.append(f'<path d="M{left} 405l300 -300" stroke="#536778" stroke-dasharray="6 4"/>')
        svg.append(f'<text x="{left+150}" y="451" text-anchor="middle">Điểm trung bình trong khoảng</text>')
        for b in cal["bins"]:
            x, y = left+300*b["score"], 405-300*b["rate"]
            color = ("#006d75", "#a53d12")[i]
            svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{3+b["n"]**0.5/2:.1f}" fill="{color}" opacity=".85"><title>{b["n"]} tin</title></circle>')
    return "\n".join(svg + ["</g></svg>"])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    result = aggregate(parser.parse_args().device)
    (DOCS / "STUDY.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", "utf8")
    (DOCS / "reliability.svg").write_text(diagram(result)+"\n", "utf8")
