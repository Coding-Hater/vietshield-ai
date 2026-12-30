"""Kiểm tra bản trình chiếu mà không cài gói hoặc chạm vào mạng."""
import subprocess

import pytest

import demo


def prepared(tmp_path, monkeypatch):
    monkeypatch.setattr(demo, "ROOT", tmp_path)
    build = tmp_path / ".demo"
    monkeypatch.setattr(demo, "BUILD", build)
    web = build / "web"
    python = build / "python" / ("Scripts/python.exe" if demo.os.name == "nt" else "bin/python")
    files = [python, tmp_path / "backend/requirements.txt", web / "dist/index.html",
             web / "dist/assets/main.js", tmp_path / "frontend/src/App.tsx"]
    files.extend(tmp_path / "frontend" / file for file in demo.WEB_FILES)
    for path in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    (build / "prepared.sha256").write_text(demo.fingerprint(web), encoding="ascii")
    return web


@pytest.mark.parametrize("check", [False, True])
def test_reuse_build_without_installer(tmp_path, monkeypatch, check):
    prepared(tmp_path, monkeypatch)
    monkeypatch.setenv("POSTGRES_PASSWORD", "unused")
    monkeypatch.setenv("VIETSHIELD_MODEL_V4_PATH", "unused")
    calls = []

    def capture(cmd, **options):
        assert "POSTGRES_PASSWORD" not in options["env"]
        assert "VIETSHIELD_MODEL_V4_PATH" not in options["env"]
        calls.append(cmd[1:])

    monkeypatch.setattr(subprocess, "run", capture)
    demo.start_local(18080, offline=not check, check=check)
    expected = [["-m", "pip", "check"]] if check else []
    assert calls == expected + [["-m", "dataset_pipeline.serve_demo", "check" if check else "18080"]]


@pytest.mark.parametrize("file", ["frontend/src/App.tsx", "backend/requirements.txt",
                                  ".demo/web/dist/assets/main.js"])
def test_stale_build_is_rejected(tmp_path, monkeypatch, file):
    prepared(tmp_path, monkeypatch)
    (tmp_path / file).write_bytes(b"changed")
    with pytest.raises(ValueError, match="--download"):
        demo.start_local(18080, offline=True)


def test_invalid_source_never_replaced(tmp_path, monkeypatch):
    path = tmp_path / "full_dataset.csv"
    path.write_bytes(b"invalid")
    monkeypatch.setattr(demo, "urlopen", lambda *a, **kw: pytest.fail("unexpected network"))
    with pytest.raises(ValueError, match="SHA-256"):
        demo.ensure_source(path, True)
    assert path.read_bytes() == b"invalid"
