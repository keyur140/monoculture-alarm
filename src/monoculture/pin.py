# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""`pin`: record the exact version of every open model BEFORE `make freeze`.

* Embedding model: the HuggingFace commit hash of the configured model.
* LLMs served by Ollama: the digest (SHA-256 of the model blob) from /api/tags.
  For other OpenAI-compatible servers, the /models listing is saved as-is.

Writes config/model_pins.json. `freeze` hashes it, `embed` loads the pinned
commit, and every LLM stage checks the served digest still matches (a
mismatch stops the run, so a silently updated model cannot slip in).
"""
from __future__ import annotations
import json
import os

import requests

from .config import ROOT

PINS = ROOT / "config" / "model_pins.json"


def load() -> dict:
    return json.loads(PINS.read_text()) if PINS.exists() else {}


def _ollama_root(base_url: str) -> str:
    b = base_url.rstrip("/")
    return b[:-3] if b.endswith("/v1") else b


def served_digest(base_url: str, model: str) -> str | None:
    try:
        r = requests.get(_ollama_root(base_url) + "/api/tags", timeout=20)
        for m in r.json().get("models", []):
            if m.get("name") == model or m.get("model") == model:
                return m.get("digest")
    except Exception:
        return None
    return None


def run(cfg: dict):
    pins = {"embedding": {}, "llms": {}}
    em = cfg["embedding"]
    if em.get("backend") == "sentence_transformers":
        from huggingface_hub import model_info
        info = model_info(em["model"], revision=em.get("revision"))
        pins["embedding"] = {"model": em["model"], "revision": info.sha}
    for name, spec in cfg["llms"].items():
        base = os.environ.get(spec["base_url_env"], "")
        if not base or base.startswith("mock"):
            continue
        d = served_digest(base, spec["model"])
        entry = {"model": spec["model"], "digest": d}
        if d is None:
            try:
                entry["models_listing"] = requests.get(base.rstrip("/") + "/models", timeout=20).json()
            except Exception as e:
                entry["error"] = str(e)
        pins["llms"][name] = entry
    PINS.write_text(json.dumps(pins, indent=2))
    print(json.dumps(pins, indent=2))
    print(f"wrote {PINS}; now run `make freeze`")
