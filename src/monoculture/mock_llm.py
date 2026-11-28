# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Deterministic fake LLM used ONLY for the offline demo / tests
(set LLM_A_BASE_URL=mock://). It lets you check the whole pipeline runs
before spending GPU time. Its outputs are meaningless for science."""
from __future__ import annotations
import json
import random
import re

from .extract import LEXICON

COMMON = ["transformer", "random forest", "logistic regression", "convolutional neural network",
          "rna-seq", "linear regression", "fine-tuning", "cohort study"]
RARE = ["agent-based model", "gaussian process", "mendelian randomization", "organoid",
        "instrumental variable", "phylogenetic", "cryo-em", "difference-in-differences",
        "qualitative interview", "zebrafish", "markov chain monte carlo", "finite element"]


def _rng(model, messages, seed):
    return random.Random(f"{model}|{seed}|{len(messages)}|{messages[-1]['content'][:200]}")


def _quoted(s: str) -> str:
    """Only the text inside triple quotes (not the prompt's own examples)."""
    a = s.find('"""')
    b = s.rfind('"""')
    return s[a + 3:b].lower() if 0 <= a < b else s.lower()


def respond(model: str, messages: list[dict], seed) -> str:
    last = messages[-1]["content"]
    sysm = messages[0]["content"] if messages[0]["role"] == "system" else ""
    r = _rng(model, messages, seed)
    if last.startswith("You extract structured facts"):
        t = _quoted(last)
        ms = [m for m in LEXICON if m in t] or [r.choice(COMMON)]
        return json.dumps({"research_question": "How can we better understand " +
                           " ".join(re.findall(r"[a-z]+", t)[30:38]) + "?",
                           "methods": ms, "datasets": [], "task": "demo task"})
    if last.startswith("List the specific methods"):
        t = _quoted(last)
        ms = [m for m in LEXICON if m in t]
        return json.dumps({"methods": ms})
    if last.startswith("Rewrite the research approach") or last.startswith("Below is a scientific abstract"):
        t = _quoted(last)
        ms = [m for m in LEXICON if m in t] or ["not stated"]
        return (f"Main method(s): {', '.join(ms)}\nData: public data\nStudy design: observational\n"
                f"Core idea in one sentence: apply {ms[0]} to the question.")
    if "Rate this approach" in last:
        rare = sum(m in last for m in RARE)
        return json.dumps({"novelty": min(7, 3 + rare + r.randint(0, 1)),
                           "feasibility": max(1, 5 - rare + r.randint(-1, 1)),
                           "quality": 4 + r.randint(-1, 1), "reason": "demo"})
    # generation
    charter = "Diversity Charter" in sysm
    challenge = "challenge that first idea" in last
    p_rare = 0.75 if challenge else (0.45 if charter else 0.12)
    # model "families" share the same favourite common methods -> monoculture
    ms = [r.choice(RARE) if r.random() < p_rare else COMMON[r.randint(0, 2)] for _ in range(2)]
    return f"I would use {ms[0]} combined with {ms[1]} on a suitable public dataset, in a careful study design."
