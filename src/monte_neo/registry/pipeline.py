"""``registry try`` for any record: run the registry's own reproduction pipeline on public data.

The registry lists the pipeline in ``index.json`` (``pipeline.files``: path -> SHA-256): the reproduce tool, the
manifest of reproducible records and the shared lab code. Every file is downloaded, checked against that hash and
written under ``<dir>/pipeline``; the imported strategy (already checked against the index and the ledger) is placed
next to it; then ``tools/reproduce.py <id>`` runs in this Python. It downloads the market data once into a cache
($REGISTRY_CACHE, default ~/.cache/trading-strategy-registry), re-runs the validation and prints the record's numbers
next to the reproduced ones. Exit code of the pipeline: 0 reproduced, 1 different, 2 data or setup error.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from monte_neo.registry.client import RegistryError, read_file, sha256_hex


def fetch(source: str, index: dict[str, Any], root: Path) -> dict[str, Any]:
    """Download and hash-check every pipeline file of ``index`` into ``root``; return the pipeline section.

    Args:
        source: Registry URL base or folder.
        index: Parsed ``index.json`` of the registry.
        root: Folder that receives the files at their registry paths.

    Raises:
        RegistryError: No pipeline in the index (code 2) or a hash mismatch (code 3); nothing is run then.
    """
    pipe = index.get("pipeline") or {}
    files: dict[str, str] = pipe.get("files") or {}
    if not files or not pipe.get("entry"):
        raise RegistryError("this registry's index.json lists no reproduction pipeline; update the registry, or use a record with a try section", 2)
    blobs = {}
    for rel, want in files.items():
        data = read_file(source, rel)
        got = sha256_hex(data)
        if got != want:
            raise RegistryError(f"SHA-256 mismatch for {rel}: the index says {want}, the file is {got}. Nothing was run.", 3)
        blobs[rel] = data
    for rel, data in blobs.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(p)
    return pipe


def run(record_id: str, dest: Path, source: str, index: dict[str, Any]) -> int:
    """Re-run one record with the registry pipeline; the imported strategy in ``dest`` is the code that runs.

    Args:
        record_id: Catalog id, e.g. ``MN-MR-ETF-004``.
        dest: Folder of the imported strategy (``strategy.py`` checked against its spec).
        source: Registry URL base or folder.
        index: Parsed ``index.json``.

    Returns:
        The pipeline's exit code: 0 reproduced, 1 different, 2 data or setup error.
    """
    if importlib.util.find_spec("pyarrow") is None:
        raise RegistryError("the reproduction pipeline stores its data as parquet: pip install 'monte-neo[parquet]'", 2)
    root = dest / "pipeline"
    pipe = fetch(source, index, root)
    manifest = json.loads((root / "reproduce" / "manifest.json").read_text(encoding="utf-8"))
    if record_id not in manifest.get("entries", {}):
        why = (manifest.get("not_reproducible") or {}).get(record_id, "it is not in the registry's reproduce/manifest.json")
        raise RegistryError(f"{record_id} cannot be re-run by the pipeline: {why}", 2)
    target = root / "strategies" / record_id
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dest / "strategy.py", target / "strategy.py")
    env = dict(os.environ)
    env.setdefault("REGISTRY_CACHE", str(Path.home() / ".cache" / "trading-strategy-registry"))
    print(f"re-running {record_id} with the registry pipeline ({len(pipe['files'])} files, hashes checked); data cache: {env['REGISTRY_CACHE']}", flush=True)
    return subprocess.run([sys.executable, str(root / pipe["entry"]), record_id], env=env, check=False).returncode
