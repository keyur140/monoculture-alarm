# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Build the exact text for each box of the OSF Preregistration template (v4)
from docs/OSF_FORM_ANSWERS.md, so the registration can be checked against the
repository word for word.

    python scripts/build_osf_responses.py            -> docs/osf_draft_responses.json

The tick-box answers (single/multi-select) are the PI's choices and are kept
in TICKS below; change them there, not on the OSF page, so the record matches.
"""
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANS = ROOT / "docs" / "OSF_FORM_ANSWERS.md"
OUT = ROOT / "docs" / "osf_draft_responses.json"
SCHEMA = "OSF Preregistration (version 4)"


def blocks(md: str) -> dict[str, str]:
    """### heading -> text inside its ```text fence."""
    out = {}
    for m in re.finditer(r"^#{2,3} ([^\n]+)\n+```text\n(.*?)\n```", md, re.S | re.M):
        out[m.group(1).strip()] = m.group(2).strip()
    return out


def join(b: dict, *names: str, titles: bool = True) -> str:
    parts = []
    for n in names:
        if n not in b:
            raise KeyError(f"section '{n}' missing from {ANS.name}")
        parts.append((f"{n}\n" if titles else "") + b[n])
    return "\n\n".join(parts)


# PI's choices (see the tick-box table in docs/OSF_FORM_ANSWERS.md)
TICKS = {
    "344-4": "Data exists but the authors have not observed it yet. At least some of the data that will be used for this analysis plan exists and is possible for the authors to access. However, the authors certify that they have not accessed any of that data and will not do so until after this plan is registered.",
    "344-17": [
        "Quasi-experimental design: The strategy to identify or estimate a causal relationship takes advantage of some particular feature(s) or circumstance(s) that helps avoid much of the need for adjustment or control variables. This may include instrumental variables, \"natural\" experiments, interrupted time series designs, difference-in-difference designs, synthetic controls, or related approaches.",
        "Simulation study: Using existing or synthetic data to assess performance of a model, mimic operation of an existing or proposed system, or predict possible outcomes in a controlled context. This may include demonstration of methods, many varieties of modeling, prediction of policy impacts, simulating behavior or outcomes in a population, and other designs.",
    ],
    "344-27": [
        "Indirect inference on causal relationship(s): This study is intended to examine a potential causal relationship, but is not designed to isolate the specific causal effect. This work may inform causal inference indirectly or advance insight toward future estimation of a causal relationship. ",
    ],
    "344-32": [
        "Subjects will not be aware of the assigned treatment during data collection (either because the subjects are not human participants or because of blinding procedures).",
        "Researchers or observers who code or interpret data for analysis will not be aware of the assigned treatments during coding.",
    ],
}


def build() -> dict:
    b = blocks(ANS.read_text(encoding="utf-8"))
    title = b["Title"]
    description = b["Description"]
    r = {
        "344-2": b["Hypotheses"],
        "344-4": TICKS["344-4"],
        "344-14": join(b, "Existing data", "Exploratory pilot (disclosed)"),
        "344-17": TICKS["344-17"],
        "344-27": TICKS["344-27"],
        "344-32": TICKS["344-32"],
        "344-38": join(b, "Blinding", "Blind analysis")
        + "\n\nCausal interpretation\nStudy 1 can support only indirect causal inference (observational panel with a measured dose; see limitations 1 and 6). Study 2 manipulates the assistant prompt with everything else held fixed, so its arm comparisons are direct causal tests of what the prompt changes in the models' output.",
        "344-40": join(b, "Study type", "Study design"),
        "344-44": b["Randomization"],
        "344-47": b["Data collection procedures"],
        "344-51": b["Sample size"],
        "344-53": b["Sample size rationale"],
        "344-55": join(b, "Starting rule", "Stopping rule"),
        "344-58": b["Manipulated variables (Study 2)"]
        + "\n\nStudy 1 has no manipulated variable (observational). Exact Study 2 prompts: src/monoculture/experiment/prompts.py (attached).",
        "344-62": b["Measured variables"],
        "344-66": b["Indices"],
        "344-71": b["Statistical models"],
        "344-75": b["Transformations"],
        "344-77": b["Inference criteria"],
        "344-79": b["Data exclusion"],
        "344-81": b["Missing data"],
        "344-83": join(b, "Robustness checks (planned)", "Multiverse analysis (planned, reported in full)",
                       "Exploratory analysis", "Open data product"),
        "344-86": join(b, "Authors", "6. Known limitations (stated in advance)", "7. Deviations log")
        + "\n\nVerification\n" + b["Summary box (fill the bundle hash after `make freeze`)"],
    }
    return {"schema": SCHEMA, "title": title, "description": description, "registration_responses": r}


def fill_hashes(text: str) -> str:
    freeze = json.loads((ROOT / "prereg" / "FREEZE.json").read_text())
    text = text.replace("[paste from prereg/FREEZE.json]", freeze["bundle_sha256"])
    # The code zip contains this file, so its hash cannot be written inside it.
    return re.sub(r"\[paste from (monoculture-alarm-v[\d.]+\.zip\.sha256)\]",
                  r"given in the attached \1 file", text)


if __name__ == "__main__":
    out = build()
    out["registration_responses"]["344-86"] = fill_hashes(out["registration_responses"]["344-86"])
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    bad = [k for k, v in out["registration_responses"].items() if isinstance(v, str) and re.search(r"[<>&]|\[paste", v)]
    print(f"wrote {OUT.relative_to(ROOT)}: {len(out['registration_responses'])} boxes",
          "| characters OSF rejects or unfilled marks in: " + ", ".join(bad) if bad else "| clean")
