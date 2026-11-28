# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Load config/study.yaml and .env; derive deterministic seeds."""
from __future__ import annotations
import hashlib
import os
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_env(path: Path | None = None) -> None:
    path = path or ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def load_config(path: str | Path | None = None) -> dict:
    path = Path(path) if path else ROOT / "config" / "study.yaml"
    with open(path) as f:
        cfg = yaml.safe_load(f)
    cfg["_path"] = str(path)
    return cfg


def sub_seed(master: int, *names: str) -> int:
    """Deterministic child seed, so each stage is reproducible on its own."""
    h = hashlib.sha256(("|".join([str(master), *names])).encode()).hexdigest()
    return int(h[:8], 16)
