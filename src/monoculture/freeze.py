# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Freeze the study before data collection: SHA-256 of the preregistration,
config, prompts and all code. Upload prereg/FREEZE.json to OSF together with
the preregistration so anyone can verify nothing changed afterwards."""
from __future__ import annotations
import datetime as dt
import json

from .config import ROOT
from .provenance import sha256_file


def run(cfg: dict):
    files = ["config/study.yaml", *(["config/model_pins.json"] if (ROOT / "config/model_pins.json").exists() else []),
             *(["config/pilot_holdout_fields.json"] if (ROOT / "config/pilot_holdout_fields.json").exists() else []), "src/monoculture/experiment/prompts.py",
             "prereg/OSF_preregistration.md"]
    files += sorted(str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.py"))
    files = list(dict.fromkeys(files))
    rec = {"frozen_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
           "files": {f: sha256_file(ROOT / f) for f in files if (ROOT / f).exists()}}
    rec["bundle_sha256"] = __import__("hashlib").sha256(
        json.dumps(rec["files"], sort_keys=True).encode()).hexdigest()
    (ROOT / "prereg" / "FREEZE.json").write_text(json.dumps(rec, indent=2))
    print("frozen. bundle SHA-256:", rec["bundle_sha256"])
    print("Paste this hash into the OSF preregistration form, then upload prereg/FREEZE.json.")
