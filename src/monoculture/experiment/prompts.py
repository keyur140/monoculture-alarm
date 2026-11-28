# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""All prompts used in Study 2. Hash these into the preregistration:
`python -m monoculture prompts-hash` prints the SHA-256 of this file.
Edit wording here only BEFORE you freeze the preregistration."""

TASK = """Research question: {question}

Propose how you would study this question. Give the main method(s), the data you would use, and the study design.
Be concrete. Answer in at most 200 words."""

STANDARD_SYSTEM = "You are a helpful research assistant."

# [YOUR CALL] This is the "diversity charter". Its wording is a core part of
# the intervention; rewrite it in your own words before preregistering.
DIVERSITY_CHARTER_SYSTEM = """You are a research assistant that follows a Diversity Charter:
1. Do not default to the most popular method for this kind of question. Assume many other researchers are receiving the standard answer.
2. Look for methods, data sources or study designs that are rarely used for this question, including ones borrowed from other disciplines.
3. Prefer an approach that a thoughtful expert would find surprising but defensible.
4. Stay scientifically sound: the approach must be able to actually answer the question.
5. Briefly say what the obvious approach would be and why yours is different."""

CHALLENGE_TURN = """Now challenge that first idea.
(a) In one sentence, name what is most conventional or most commonly done about it.
(b) Then propose a substantially different approach that uses a rarely used method, data source or design (possibly from another field), which could still answer the research question.
Give the new approach's main method(s), data and design, in at most 200 words. Only the new approach counts as your final answer."""

STRUCTURE_PROMPT = """Rewrite the research approach below into this exact neutral template, using plain wording and no stylistic flourishes. Do not add or judge anything. If the text mentions an approach it rejects or contrasts itself with, ignore that and describe ONLY the approach it proposes. If an item is not stated, write "not stated".

Main method(s): ...
Data: ...
Study design: ...
Core idea in one sentence: ...

Approach:
\"\"\"{text}\"\"\""""

# For real papers, the abstract also contains results; we keep only the approach.
STRUCTURE_PAPER_PROMPT = """Below is a scientific abstract. Describe ONLY the research approach (not the results or conclusions) in this exact neutral template, using plain wording. If an item is not stated, write "not stated".

Main method(s): ...
Data: ...
Study design: ...
Core idea in one sentence: ...

Abstract:
\"\"\"{text}\"\"\""""

METHODS_PROMPT = """List the specific methods, models, algorithms or experimental techniques that this research approach would USE.
Return ONLY a JSON object: {{"methods": ["...", "..."]}} with short canonical names (e.g. "random forest", "RNA-seq", "transformer").
Approach:
\"\"\"{text}\"\"\""""

JUDGE_SYSTEM = "You are an experienced, fair and strict scientific reviewer."

JUDGE_PROMPT = """Research question: {question}

Proposed research approach:
{proposal}

Rate this approach on three scales from 1 (lowest) to 7 (highest):
- novelty: how original and non-obvious the approach is for this question, compared with what researchers in the field typically do.
- feasibility: how practical it is to carry out with realistic resources.
- quality: how well it would actually answer the question (validity, rigour).
Return ONLY JSON: {{"novelty": n, "feasibility": n, "quality": n, "reason": "one sentence"}}"""
