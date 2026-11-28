# Decisions that should be yours

Each item is marked `[YOUR CALL]` in `config/study.yaml`, `prompts.py`, `analyze.py` or the preregistration. I set a default and say why. Change any of them **before** `make freeze`; after that, every change goes in the deviations log.

| # | Decision | Default I set | Why | Where |
|---|---|---|---|---|
| 1 | Main causal comparison | **LLM-dose DiD is primary** (decided 2026-11-07); the country-access DiD is secondary and keeps its first-stage pass test | Country access was set by policy, so it looked like the cleanest natural experiment. But in both pilot runs blocked-country papers adopted AI-style words at least as fast (run 2: β = −0.68 SD, one-sided p = 0.82), so country access does not separate exposed from unexposed. The dose design measures exposure directly. | `did.primary_test`, `did.first_stage_gate` |
| 2 | Restricted country list | CN, RU, IR, KP, SY, CU, HK; wider 10-country list (adds BY, VE, MO) as robustness | Decided 2026-11-28: only countries confirmed by a dated 2023 source (Business Today, 3 Apr 2023). OpenAI's own page could not be retrieved. | `country_access.restricted`, `restricted_robustness` |
| 3 | How to assign a paper to a country | All authors must be in one group (mixed teams excluded) | Cleanest exposure. First-author rule keeps more papers but blurs exposure; it runs as a robustness check. | `country_access.assignment` |
| 4 | End of the primary window | 2024-12-31 | DeepSeek and similar models spread in China from early 2025, which closes the gap between groups. | `primary_window_end` |
| 5 | Primary diversity metric | Vendi score | Interpretable ("effective number of distinct ideas") and used in recent diversity work. Mean pairwise distance is simpler but less sensitive to clusters. | `diversity.primary_metric` |
| 6 | Embedding model | BAAI/bge-base-en-v1.5 | Strong open model, runs on one GPU. SPECTER2 is built for science papers and is a good robustness model. | `embedding.model` |
| 7 | Cell sample size and time unit | 100 papers per field x group x **year** (min 100), every matching work fetched | Pilot: restricted-country cells were too small per half-year. Check with `make power`. | `sample_per_cell`, `period`, `max_works_per_query` |
| 7b | Cell unit | OpenAlex field (subfield as robustness) | Simulation: subfield cells gave about 25% false positives at alpha .05, field cells gave the nominal rate. | `field_data.unit` |
| 7c | Composition covariates | mean log team size, share bioRxiv, log cell size | Pilot: who is in each group changed a lot over time (author-country data 40% to 86%). | `did.covariates` |
| 8 | Wording of the Diversity Charter | 5-point draft | This **is** the intervention. It should be in your words, and could reuse your ethical-charter study's style. | `prompts.py` |
| 9 | Wording of the challenge turn | "Name what is conventional, then replace it" | Mirrors "challenge the user's first idea" from the original plan. | `prompts.py` |
| 10 | Human baseline years | Papers from 2019 to 2021 | Before ChatGPT, so the human ideas are not AI-influenced. Trade-off: the models may have seen these papers in training. | `question_source_years` |
| 11 | Non-inferiority margin for quality | 0.5 points on a 1 to 7 scale | About a "small" drop. Stricter (0.3) needs more questions. | `NI_MARGIN` in `analyze.py` |
| 12 | Which models generate and judge | Llama 3.1 8B, Qwen 2.5 14B, Mistral Nemo 12B; judges Gemma 2 27B, Phi-4 | Five different families so judges never rate their own family. Swap for newer open models you can run. | `llms:` |
| 13 | Rare-method threshold | Bottom 10% of corpus method frequency | Matches the "rare methods" idea. 5% is stricter. | `rare_method_quantile` |
| 14 | Study 2 primary metric | Within-question Vendi (do repeated asks of the same question get the same answer?) | That is exactly the "everyone gets the same idea" worry. Pooled distinct methods (Carlon-style) is reported too. | `analyze.py` |
| 15 | Smallest effect that matters (SESOI) | ±0.2 SD | A conventional "small" effect. A null result is called "equivalent to zero" only if effects this big are ruled out. Smaller (0.1) needs much more data. | `did.sesoi_sd` |
| 16 | Preprint servers | arXiv, bioRxiv, medRxiv, OSF Preprints, SSRN, ChemRxiv (**decided 2026-11-14**) | Covers physics/CS/maths, biology, medicine, psychology and social science, economics/law, chemistry. SSRN and OSF records often lack abstracts, so their counts are smaller than their size suggests. | `field_data.source_ids` |
| 17 | Idea summaries | 150 papers per cell, same template as Study 2 (**decided 2026-11-14**) | Measures ideas rather than wording. More papers per cell = tighter numbers but more GPU time. | `summaries.per_cell` |
| 18 | Split-sample share for the dose | One third of each cell | Keeps the AI-use measure and the diversity measure on different papers. | `llm_dose.split_sample_fraction` |

## Things only you can do
- Check the blocked-country list against an archived copy of OpenAI's 2023 supported-countries page, and cite it.
- Right before freezing: run `make pin` (records exact model versions) and set `snapshot.expected_release` to the current OpenAlex snapshot date.
- After `make study1-blind`: read the blinded report, then post its hash on OSF before `make unblind`.
- Read the 100 idea summaries in `CHECK_ME_idea_summaries.csv` and note whether they keep the idea and drop the style.
- Deposit `data/works.parquet` and the fetch run folder on OSF (OpenAlex data is CC0).
- Hand-check 200 extractions (`VALIDATE_ME_extraction_sample.csv`) and report accuracy.
- Read 30 to 50 random proposals per arm yourself before trusting the judge scores.
- Write the interpretation. The report gives numbers, not conclusions.
