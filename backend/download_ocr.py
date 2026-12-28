"""Tải trước trọng số từ hai phiên bản cố định, tách khỏi API."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

MODELS = {
    "PP-OCRv5_mobile_det": (
        "0d63e78e2b680928f6b1747d76a08db6e645efb7",
        "afa1820cb16c1fd0dad589d0f8b389139061c1ef6d68019685fd07be997dda5b",
    ),
    "latin_PP-OCRv5_mobile_rec": (
        "ab2cd5cc5fa6309be2e5acdfe66eca2c2c127d57",
        "53cdc8b481a7394bb108f96d0fb3432b0a8f392e22c7d18f06dbb2d42b8b25f9",
    ),
}


def main():
    root = Path(__file__).resolve().parents[1] / "artifacts" / "ocr"
    for name, (revision, digest) in MODELS.items():
        folder = root / name
        folder.mkdir(parents=True, exist_ok=True)
        for filename in ("inference.json", "inference.yml", "inference.pdiparams"):
            url = f"https://huggingface.co/PaddlePaddle/{name}/resolve/{revision}/{filename}"
            with urlopen(url, timeout=60) as response:
                data = response.read()
            if filename.endswith(".pdiparams") and sha256(data).hexdigest() != digest:
                raise ValueError(f"Sai SHA-256 của {name}")
            (folder / filename).write_bytes(data)
            print(name, filename, sha256(data).hexdigest())


if __name__ == "__main__":
    main()
