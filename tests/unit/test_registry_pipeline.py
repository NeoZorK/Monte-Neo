"""``monte-neo registry try`` on records without a try section: the registry's reproduction pipeline (offline)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_registry import _w, make_registry

from monte_neo.cli import registry_cmd
from monte_neo.registry import pipeline

FAKE = (
    "import os, sys, pathlib\n"
    "root = pathlib.Path(__file__).resolve().parents[1]\n"
    "code = (root / 'strategies' / sys.argv[1] / 'strategy.py').read_text()\n"
    "pathlib.Path(os.environ['REGISTRY_CACHE'], 'ran.txt').write_text(sys.argv[1] + '|' + str('def signal' in code))\n"
    "print('REPRODUCED')\n"
)


def _with_pipeline(root: Path, *, manifest_ids: tuple[str, ...] = ("T-001",), tamper: bool = False) -> None:
    spec_p = root / "specs" / "T-001.spec.json"
    spec = json.loads(spec_p.read_text())
    spec.pop("try")
    spec_sha = _w(root, "specs/T-001.spec.json", json.dumps(spec))
    files = {"tools/reproduce.py": _w(root, "tools/reproduce.py", FAKE),
             "reproduce/manifest.json": _w(root, "reproduce/manifest.json", json.dumps(
                 {"entries": {i: {"lab_name": "x"} for i in manifest_ids}, "not_reproducible": {"T-001": "a returns-only book"}}))}
    if tamper:
        (root / "tools" / "reproduce.py").write_text(FAKE + "# changed\n")
    idx_p = root / "index.json"
    idx = json.loads(idx_p.read_text())
    idx["records"][0]["files"]["spec"]["sha256"] = spec_sha
    idx["pipeline"] = {"entry": "tools/reproduce.py", "files": files}
    idx_p.write_text(json.dumps(idx))


@pytest.fixture()
def preg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = make_registry(tmp_path / "registry")
    monkeypatch.setenv("MONTE_NEO_REGISTRY", str(root))
    monkeypatch.setenv("REGISTRY_CACHE", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pipeline.importlib.util, "find_spec", lambda name: object())
    return root


def test_try_runs_pipeline_with_imported_code(preg: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _with_pipeline(preg)
    assert registry_cmd.main(["try", "T-001", "--dir", str(tmp_path / "s")]) == 0
    assert (tmp_path / "ran.txt").read_text() == "T-001|True"
    assert (tmp_path / "s" / "pipeline" / "tools" / "reproduce.py").is_file()
    assert "hashes checked" in capsys.readouterr().out


def test_try_refuses_tampered_pipeline(preg: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _with_pipeline(preg, tamper=True)
    assert registry_cmd.main(["try", "T-001", "--dir", str(tmp_path / "s")]) == 3
    assert "SHA-256 mismatch for tools/reproduce.py" in capsys.readouterr().err
    assert not (tmp_path / "ran.txt").exists()


def test_try_record_not_in_manifest(preg: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _with_pipeline(preg, manifest_ids=())
    assert registry_cmd.main(["try", "T-001", "--dir", str(tmp_path / "s")]) == 2
    assert "a returns-only book" in capsys.readouterr().err


def test_try_without_pipeline_in_index(preg: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _with_pipeline(preg)
    idx = json.loads((preg / "index.json").read_text())
    idx.pop("pipeline")
    (preg / "index.json").write_text(json.dumps(idx))
    assert registry_cmd.main(["try", "T-001", "--dir", str(tmp_path / "s")]) == 2
    assert "no reproduction pipeline" in capsys.readouterr().err


def test_try_needs_pyarrow(preg: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _with_pipeline(preg)
    monkeypatch.setattr(pipeline.importlib.util, "find_spec", lambda name: None)
    assert registry_cmd.main(["try", "T-001", "--dir", str(tmp_path / "s")]) == 2
    assert "monte-neo[parquet]" in capsys.readouterr().err
