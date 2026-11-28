# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Run provenance: run folders, SHA-256 hashes, manifests, logs.

Every stage runs inside a Run. A run folder looks like:

runs/<run_id>/
  manifest.json      config hash, inputs+outputs with SHA-256, env, timings
  config.yaml        exact config copy used
  log.txt            full log
  outputs/...        stage outputs
"""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import logging
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

from .config import ROOT

RUNS = Path(os.environ.get("MONO_RUNS_DIR", ROOT / "runs"))

CHUNK = 1 << 20


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_json(obj) -> str:
    return sha256_text(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str))


def _pkg_versions() -> dict:
    out = {}
    for name in ["numpy", "pandas", "scipy", "sklearn", "statsmodels",
                 "sentence_transformers", "torch", "yaml", "requests"]:
        try:
            mod = __import__(name)
            out[name] = getattr(mod, "__version__", "?")
        except Exception:
            out[name] = None
    return out


def _git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return None


def _code_hash() -> str:
    """Hash of all source files, so a manifest pins the exact code version."""
    h = hashlib.sha256()
    for p in sorted((ROOT / "src").rglob("*.py")):
        h.update(str(p.relative_to(ROOT)).encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def cfg_path_rel(p):
    p = Path(p)
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)


class Run:
    def __init__(self, stage: str, cfg: dict, run_id: str | None = None):
        self.stage = stage
        self.cfg = cfg
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        # short random suffix so two runs started in the same second never collide
        self.run_id = run_id or f"{stamp}_{stage}_{os.urandom(2).hex()}"
        self.dir = RUNS / self.run_id
        self.out = self.dir / "outputs"
        self.out.mkdir(parents=True, exist_ok=True)
        self.inputs: dict[str, str] = {}
        self.outputs: dict[str, str] = {}
        self.notes: dict = {}
        self.t0 = time.time()
        self.log = logging.getLogger(f"monoculture.{self.run_id}")
        self.log.setLevel(logging.INFO)
        self.log.handlers.clear()
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        fh = logging.FileHandler(self.dir / "log.txt")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(fmt)
        self.log.addHandler(fh)
        self.log.addHandler(sh)
        # Save the EXACT config used (including any in-memory overrides),
        # plus the hash of the source file it came from.
        import yaml
        (self.dir / "config.yaml").write_text(
            yaml.safe_dump({k: v for k, v in cfg.items() if k != "_path"}, sort_keys=False))
        self.source_config_sha256 = sha256_file(cfg["_path"])
        self.log.info("run %s started (stage=%s)", self.run_id, stage)

    def add_input(self, path: str | Path):
        p = Path(path)
        if p.is_file():
            self.inputs[str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)] = sha256_file(p)

    def add_output(self, path: str | Path):
        p = Path(path)
        if p.is_file():
            self.outputs[str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)] = sha256_file(p)

    def finish(self, status: str = "ok"):
        for p in sorted(self.out.rglob("*")):
            if p.is_file():
                self.add_output(p)
        manifest = {
            "run_id": self.run_id,
            "stage": self.stage,
            "status": status,
            "author": self.cfg.get("author"),
            "started_utc": dt.datetime.fromtimestamp(self.t0, dt.timezone.utc).isoformat(),
            "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "duration_s": round(time.time() - self.t0, 2),
            "config_sha256": sha256_file(self.dir / "config.yaml"),
            "source_config_file": cfg_path_rel(self.cfg["_path"]),
            "source_config_sha256": self.source_config_sha256,
            "code_sha256": _code_hash(),
            "git_commit": _git_commit(),
            "seed": self.cfg.get("seed"),
            "python": sys.version,
            "platform": platform.platform(),
            "packages": _pkg_versions(),
            "inputs_sha256": self.inputs,
            "outputs_sha256": self.outputs,
            "notes": self.notes,
        }
        (self.dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
        # One-line ledger across all runs, for an audit trail
        with open(RUNS / "LEDGER.jsonl", "a") as f:
            f.write(json.dumps({k: manifest[k] for k in
                                ["run_id", "stage", "status", "finished_utc",
                                 "config_sha256", "code_sha256"]}) + "\n")
        self.log.info("run %s finished: %s (%.1fs)", self.run_id, status, time.time() - self.t0)
        return manifest

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            self.log.exception("run failed")
            self.finish(status=f"failed: {exc_type.__name__}: {exc}")
            return False
        self.finish()
        return False


DATA = Path(os.environ.get("MONO_DATA_DIR", ROOT / "data"))


def data_path(*parts) -> Path:
    p = DATA.joinpath(*parts)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p
