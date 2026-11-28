# OSF form answers (paste-ready)

Generated from prereg/OSF_preregistration.md by stripping Markdown and replacing the characters OSF rejects (less-than, greater-than, ampersand) with words. Template: OSF Preregistration. Paste each block into the box of the same name.


## 1. Study information

### Title

```text
The Monoculture Alarm: does access to large language models narrow the diversity of scientific ideas, and can an "anti-monoculture" assistant widen it?
```

### Authors

```text
Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X (https://orcid.org/0009-0008-5261-043X))
1. MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK
2. Independent researcher

Conducted independently; not an official Brunel University London project.
```

### Description

```text
Millions of researchers now ask the same few AI models for ideas. Carlon et al. (2026) showed that frontier models, given the research questions of 1,000 arXiv papers, suggested only 59 to 96 distinct models against 1,232 in the real papers, and that 78 to 90% of the methods the papers used never appeared. Si et al. (2024) found LLM ideas were rated more novel than experts' but were less diverse. No study has tested whether real researchers' ideas narrow when they gain access to AI, and none has tested a fix. This project is fully computational and involves no human participants.

Study 1 (field data) uses public metadata (a dated OpenAlex snapshot covering six preprint servers: arXiv, bioRxiv, medRxiv, OSF Preprints including PsyArXiv and SocArXiv, SSRN and ChemRxiv; 2018 to 2026) and a difference-in-differences design. The primary test asks whether idea diversity fell more, after ChatGPT's release (30 Nov 2022), in cells whose papers took up LLM-style writing more (measured dose). A secondary test compares authors with and without official access to ChatGPT.

Study 2 (computational experiment) gives open-source LLMs the research questions of real pre-2022 papers under three assistant conditions (standard, "diversity charter", "anti-monoculture") and compares the diversity, rarity, novelty and quality of their proposals with each other and with the approaches the real papers used.
```

### Hypotheses

```text
Study 1
- H1 (primary, LLM dose). Cells (field × country group) whose rate of LLM-style "marker" vocabulary rose more after ChatGPT show a larger fall in idea diversity (continuous DiD: dose = each cell's post-minus-pre rise in marker rate, z-scored; β less than 0 on the primary metric). Tested two-sided.
- H1-country (secondary). After treatment, the idea diversity of access-country cells falls relative to restricted-country cells (binary DiD, β less than 0). Tested two-sided, and interpreted only if H1-FS passes.
- H1-FS (first-stage pass test for H1-country). The rate of LLM-style vocabulary rises more in access cells than in restricted cells (β greater than 0, one-sided p less than .05). If it fails, H1-country is reported in full but labelled "not interpretable as an AI effect".

Study 2
- H2a (replication). Proposals from the standard assistant use rare methods less often than the real papers do (rare-method rate: standard less than human).
- H2b. The diversity-charter assistant produces more within-question diversity than the standard assistant.
- H2c. The anti-monoculture assistant produces more within-question diversity than the standard assistant.
- H2d. The diversity-charter assistant has a higher rare-method rate than the standard assistant.
- H2e. The anti-monoculture assistant has a higher rare-method rate than the standard assistant.
- H2f (non-inferiority). The quality ratings of the charter and anti-monoculture proposals are not worse than standard by more than 0.5 points on a 1 to 7 scale.
```


## 2. Design plan

### Study type

```text
Observational study (Study 1, secondary analysis of existing public metadata) and computational experiment (Study 2, no human participants).
```

### Blinding

```text
Study 2: judge models see only the research question and a neutral structured summary of each proposal (same four-field template for human papers and all AI arms), in a random order, with no arm or model label. The same structuring prompt is applied to every proposal.
```

### Study design

```text
Study 1. Panel of cells c = (OpenAlex field × country group), periods t = years 2018 to the last complete year (half-years and subfield cells are robustness checks). Country group: a paper is "restricted" if all author countries are on the restricted list, "access" if none are, and excluded if mixed (first-author assignment is a robustness check). Restricted list (ChatGPT officially unavailable): CN, RU, IR, KP, SY, CU, HK. Each is confirmed by a dated 2023 source (Business Today, 3 April 2023: "ChatGPT is unavailable in China, North Korea, Iran, Russia, Syria, Hong Kong and Cuba"); OpenAI's own supported-countries page could not be retrieved at registration. Robustness check: the wider list CN, RU, IR, KP, SY, CU, BY, VE, HK, MO (adds Belarus, Venezuela and Macau, not confirmed by a 2023 source). Primary window ends 2024-12-31, before domestic LLMs (e.g. DeepSeek) became widespread in restricted countries. Primary test: the continuous LLM-dose DiD on this panel (H1). Secondary designs: (a) the binary country-access DiD (H1-country, gated by H1-FS); (b) early-adopting fields (Computer Science) vs late fields (life sciences).

Study 2. Within-question design. For each of N = 300 research questions, every generator model (≥ 3 open-source families) produces K = 5 proposals in each of three conditions. Arms: human (the real paper), standard, diversity_charter, anti_monoculture. Exact prompts are in src/monoculture/experiment/prompts.py (SHA-256 bbf21136339bc87a70134dd551bb53be98eddc8d14350b914297b142e73bfaf5).
- standard: system prompt "You are a helpful research assistant."
- diversity_charter: system prompt with a five-point Diversity Charter (avoid the default method, look for rarely used methods/data/designs, prefer surprising but defensible, stay sound, name the obvious approach and differ from it).
- anti_monoculture: the charter, plus a second turn that makes the model name what is conventional about its first idea and replace it with a substantially different approach using a rarely used method. Only the second answer counts.
```

### Randomization

```text
Seeds for all sampling and generation derive deterministically from the master seed 20261025 with SHA-256 (config.sub_seed). Judge order is a seeded random permutation.
```


## 3. Sampling plan

### Existing data

```text
Registration prior to analysis of the confirmatory data. The OpenAlex metadata exist publicly. Before registration the author downloaded and analysed data for two fields only (Neuroscience; Physics and Astronomy) in the disclosed exploratory pilot below; those two fields are excluded from every confirmatory analysis. No data from the other fields, and no data from medRxiv, OSF Preprints, SSRN or ChemRxiv, have been downloaded or analysed for these outcomes. Study 2 generation has not been run. The prereg/FREEZE.json file (its bundle hash is given in the OSF form) is created before the first confirmatory data download and fixes the config, prompts, model pins and code. Every later run records its config and code hash, so any deviation is visible.
```

### Exploratory pilot (disclosed)

```text
Before registration, we ran one exploratory holdout pilot on two OpenAlex fields, Neuroscience and Physics and Astronomy, using the OpenAlex parquet snapshot of 2026-10-14 (arXiv + bioRxiv, 2018–2026, up to 8,000 papers per field-year, seed 20261025). Its purpose was to check feasibility: data coverage, the size of the restricted-country group, and whether the pipeline runs end to end on real data. Run 1 used an offline TF-IDF/LSA embedding stand-in; run 2 used the preregistered model (BAAI/bge-base-en-v1.5). Both pilot fields are excluded from every confirmatory Study 1 analysis (config/pilot_holdout_fields.json), so the pilot cannot inform the confirmatory test. The pilot sample, its SHA-256 hashes and the full pilot report are released with the project.

The pilot was run twice. Run 1 (TF-IDF embeddings, original design) showed that restricted-country papers adopted LLM-style vocabulary at least as fast as access-country papers, that pre-trends differed, and that the restricted group is small. It is kept and disclosed as a superseded run. Run 2, the reported pilot, used the revised design below with the preregistered embedding model on the same saved sample (all 98,495 papers; run 1 had analysed a hand-picked subset of 82,092 from five subfields). Its first-stage pass test failed, so its headline was the dose design (null). No further pilot runs were made.

Design changes made because of pilot run 1 (all before registration):
1. First-stage pass test (H1-FS) added for the country DiD. After pilot run 2 (which failed this test again), the PI made the LLM-dose DiD the primary test (H1) on 2026-11-07, and the country DiD became a secondary analysis (H1-country) that keeps the pass test.
2. Yearly periods instead of half-years; cell size n = 100 instead of 400.
3. Every matching work is fetched (no per-query cap).
4. Cell-level composition covariates added.
5. Webb wild-bootstrap weights instead of Rademacher.
6. Subfield cells were considered as the main unit, but a simulation showed they give too many false positives (about 25% at α = .05), so field cells stay primary and subfield cells are a robustness check.

Further changes made on 2026-11-14, before registration and without any new look at pilot or confirmatory data (they are design improvements, not responses to results):
7. Four more preprint servers (medRxiv, OSF Preprints, SSRN, ChemRxiv), pinned by OpenAlex source ID.
8. Data come from a dated OpenAlex parquet snapshot (release date and manifest hash recorded) instead of the live API.
9. Split-sample dose: in each cell a random third of papers measures the AI-use dose and the other two thirds measure diversity.
10. Two new secondary outcomes: diversity of LLM-written neutral idea summaries (vendi_idea) and diversity with LLM-style words removed (vendi_destyled).
11. An equivalence test (TOST, SESOI ±0.2 SD), a parallel-trends sensitivity bound, a blind-analysis pass, and pinned model versions.
```

### Data collection procedures

```text
OpenAlex parquet snapshot on S3 (fetch_backend: snapshot). The release date and the SHA-256 of the snapshot manifest are recorded, and the run stops if the release differs from the one written into config/study.yaml at freeze (snapshot.expected_release). Sources, pinned by OpenAlex source ID: arXiv (S4306400194), bioRxiv (S4306402567), medRxiv (S3005729997), OSF Preprints (S4306401127, includes PsyArXiv, SocArXiv, EdArXiv), SSRN (S4210172589), ChemRxiv (S4393918830). English-language works with abstracts over 50 characters, publication years 2018 to 2026. Every matching work is used (no sampling cap). Because OpenAlex replaces the snapshot over time, the extracted works.parquet and the fetch run folder (CC0 data) will be deposited on OSF so the exact sample can be reused. The live-API fetcher (fetch_backend: api) is kept as a fallback; switching to it is a deviation.
```

### Sample size

```text
- Study 1: all OpenAlex fields with data, except the two pilot fields (Neuroscience; Physics and Astronomy). Each cell is subsampled to n = 100 papers (cells with fewer than 150 papers are dropped, because one third of each cell goes to the dose measure and two thirds, at least 100, to the diversity measure). Idea summaries are made for a seeded random sample of 150 papers per cell, and vendi_idea uses 60 of the summarised papers in the diversity part of each cell.
- Study 2: 300 questions (stratified equally by field) × ≥ 3 models × 3 conditions × 5 samples = ≥ 13,500 proposals, plus 300 real-paper approaches.
```

### Sample size rationale

```text
- Study 1: simulation-based power analysis (make power, output in runs/*_power/). With the configured cell sizes, power is reported in docs/VALIDATION.md (section "v0.4 power"). Power and the false-positive rate are estimated for the primary dose test with 24 fields (the 26 OpenAlex fields minus the 2 pilot fields). Results (make power, 50 simulated corpora per row, 24 fields, primary dose test, cluster-robust p at α = .05; files in docs/power_v04/):

| Planted narrowing (share of post-period papers pulled to the field's most popular idea) | Mean β (SD units) | Power (p less than .05) | Share of runs "equivalent to zero" (TOST, ±0.2 SD) |
| none (null) | −0.00 | 6% (false-positive rate) | 72% |
| 5% | −0.09 | 26% | 52% |
| 10% | −0.24 | 84% | 2% |
| 20% | −0.55 | 100% | 0% |

So the study is well powered for effects of about 0.25 SD and larger, and, when there is no effect, it usually (about 7 times in 10) shows equivalence to zero rather than an inconclusive null. Effects below about 0.1 SD are likely to be missed. With the preregistered wild-bootstrap p, the false-positive rate in simulation was 5% (20 null corpora), against 10% for the plain cluster-robust p.
- Study 2: paired design; with 300 questions, power is 80% to detect a within-question standardized effect d_z = 0.20 at α = 0.01 (the strictest Holm step for 5 tests).
```

### Stopping rule

```text
Fixed sample; no interim looks at outcomes.
```

### Starting rule

```text
Pilot testing ended on 2026-11-06 with one reported exploratory run (run 2); no further pilot runs were made. Confirmatory data collection (make study1-blind, then make study2) starts only after this plan is registered, using the code, config and model pins fixed by prereg/FREEZE.json. Data collection ends when every matching work in the dated snapshot has been fetched (Study 1) and every planned proposal and rating has been generated (Study 2).
```


## 4. Variables

### Manipulated variables (Study 2)

```text
Assistant condition: standard / diversity_charter / anti_monoculture (plus human reference arm).
```

### Measured variables

```text
- Embeddings: BAAI/bge-base-en-v1.5 of title + abstract (Study 1) or of the structured summary (Study 2).
- Idea summaries (Study 1): for a seeded sample of 150 papers per cell, an open-source LLM rewrites title + abstract into the same neutral four-field template used for blinding in Study 2 (main method, data, study design, core idea; no results, no style). A random 100 are written to CHECK_ME_idea_summaries.csv for the PI to read and report on.
- Embedding model and LLM versions are pinned before freeze (make pin: HuggingFace commit, Ollama digests in config/model_pins.json); a run stops if a served model no longer matches its pin.
- Methods and datasets: extracted by an open-source LLM with a fixed JSON prompt; names normalised. Extraction accuracy will be checked by the PI by hand on 200 random papers (VALIDATE_ME_extraction_sample.csv) and reported.
- LLM-marker vocabulary rate: per-1,000-word rate of a fixed word list (Kobak et al. 2024; Liang et al. 2024), listed in config/study.yaml. Split sample: in each cell, a seeded random third of papers gives the dose; the remaining two thirds give every diversity outcome.
- Judge ratings (Study 2): novelty, feasibility, quality, 1 to 7, from ≥ 2 judge models of different families than the generators where possible.
```

### Indices

```text
- Primary diversity metric (Study 1): Vendi score (q = 1), the exponential of the entropy of the eigenvalues of the cosine-similarity matrix / n, computed on equal-size subsamples and averaged.
- Secondary: vendi_idea, the Vendi score of the idea summaries (diversity of ideas, not wording); vendi_destyled, the Vendi score of title + abstract with all LLM-style marker words removed before embedding; mean pairwise cosine distance; dispersion around the centroid; Hill-1 number of k-means clusters (200-cluster codebook fit on pre-period papers only); Hill-1 of OpenAlex topics; rarefied method richness.
- Primary Study 2 metric: within-question Vendi of all proposals (models × samples) for a question in an arm.
- Rare-method rate: share of proposed methods whose corpus frequency (fuzzy name match) is at or below the 10th percentile of method frequencies, or unseen.
- Human recall: share of the real paper's methods the arm proposed. Pooled distinct methods (one proposal per question per arm, equal n) and the share of human-paper methods never proposed (Carlon-style).
```


## 5. Analysis plan

### Statistical models

```text
Study 1: OLS two-way fixed effects
Primary (H1): y_ct = α_c + γ_t + β · (Dose_c × Post_t) + δ'X_ct + ε_ct, where Dose_c is the cell's post-minus-pre rise in LLM-marker rate (z-scored across cells). Secondary (H1-country): the same with Access_c (0/1) instead of Dose_c. Outcomes are standardised by their pre-period SD (β in SD units). X_ct are cell-level composition covariates: mean log team size, log cell size, and the share of each preprint server in the cell. SEs clustered by field; p-values from a wild cluster bootstrap (Webb six-point weights, null imposed, 999 reps). Event study with period-specific coefficients (reference = 2022). Pre-trend test: differential linear trend in the pre-period (1 df). Parallel-trends sensitivity: a simplified relative-magnitudes bound (after Rambachan and Roth 2023): the breakdown value M̄ at which a post-period bias of M̄ times the largest pre-period event-study deviation would make the 95% CI reach 0. M̄ ≥ 1 is reported as robust to trend violations as large as any seen before treatment.

Study 2: unit = question. For each comparison, paired difference across questions: paired t-test, 2,000-rep bootstrap 95% CI, Cohen's d_z. Non-inferiority: lower bound of the 95% bootstrap CI of (arm − standard) quality greater than −0.5.
```

### Transformations

```text
- Post_t: a paper is post-treatment if published on or after 2022-12-01 (ChatGPT release 30 Nov 2022); a cell-period counts as post if most of its papers are post (with yearly periods: 2023 onward).
- Dose_c (H1): each cell's mean LLM-marker rate after minus before treatment, measured on the dose third of its papers, then z-scored across cells (mean 0, SD 1).
- Access_c (H1-country): 1 for access-country cells, 0 for restricted-country cells; mixed-country papers are excluded.
- Outcomes: each diversity outcome is standardised as (y minus its pre-period mean) divided by its pre-period SD, so β is in SD units.
- Covariates: mean log team size, log cell size, and the share of each preprint server in the cell, entered as is.
- Study 2: judge ratings stay on their 1 to 7 scale; method names are normalised (lower case; text in brackets and punctuation removed; simple plural endings stripped) before frequency and rarity counts. Differences are paired within question.
```

### Inference criteria

```text
α = 0.05 two-sided. Study 1 primary (H1, LLM dose) uses the wild-bootstrap p (Webb weights). Equivalence: the smallest effect size of interest is ±0.2 SD (a conventional small effect, set before any confirmatory data). If H1 is not significant, two one-sided t-tests (df = clusters − 1) decide whether the result is "equivalent to zero" (both p less than .05, so no effect as large as 0.2 SD) or "inconclusive". Study 2 confirmatory family (H2a to H2e, 5 tests) uses Holm correction.
```

### Data exclusion

```text
Non-English works; works without abstracts; mixed-country teams (both Study 1 tests use the field × country-group panel); cells less than 150 papers; Study 2 questions whose extracted research question is less than 20 characters or whose paper has no extracted method. Unparseable judge outputs are treated as missing.
```

### Blind analysis

```text
The first confirmatory run is blind: make study1-blind runs every stage, then the DiD, multiverse and report on a panel whose treatment values (dose or access) are randomly reassigned across cells. The PI checks this blinded report for errors and data problems, and posts its hash to OSF. Then make unblind runs the real analysis once. The run ledger records the order. Any change to code or config after the blinded run is a deviation and is logged.
```

### Missing data

```text
Complete-case at the cell / question level. We report the parse-failure rate of every LLM step.
```

### Robustness checks (planned)

```text
Placebo treatment date (2020-12-01, pre-period data only); the wider 10-country restricted list (output robustness_country_list.json); full window including 2025+; subfield cells (clustered on field); half-year periods; no composition covariates; first-author country assignment; secondary metrics; alternative embedding model (allenai/specter2_base, built for scientific papers); the secondary designs (country access, early vs late fields); each preprint server on its own and arXiv + bioRxiv only (the original scope); lexicon-only method extraction; judge reliability (Krippendorff's α).
```

### Multiverse analysis (planned, reported in full)

```text
We will run the primary Study 1 test (LLM-dose DiD) under every combination of: 6 diversity metrics × 2 country-assignment rules × 2 windows × weighted/unweighted × keeping/dropping the transition period (2023 with yearly periods; 2022H2 and 2023H1 with half-years) (96 specifications), and publish the full specification curve. Decision rule: we call the narrowing finding robust only if the primary test is significant AND more than 50% of specifications are negative and significant at .05; fragile if the primary test is significant but this share is below 50%; otherwise equivalent to zero if the equivalence test passes, or inconclusive if it does not. We will not choose a specification after seeing results.
```

### Open data product

```text
We will release the field × year Idea Diversity Index (Vendi score with bootstrap CIs, indexed to 2018–2022 = 100) as an open dataset (CC BY 4.0) with a data card and SHA-256 hashes, whatever the hypothesis tests show.
```

### Exploratory analysis

```text
Cross-model similarity for the same question (do different vendors converge?); novelty and feasibility of each arm vs human; heterogeneity by field.
```


## 6. Known limitations (stated in advance)

```text
1. Study 1 is observational. Restricted-country researchers could still reach ChatGPT through VPNs or APIs, and domestic models appeared over time; both bias β toward zero. Country groups differ in many ways; the design assumes parallel trends, which we test.
2. Embedding diversity measures diversity of wording and topic as seen by one model, not "ideas" directly. Secondary metrics and alternative embedders address this partly.
3. Study 2 shows what AI assistants suggest, not what researchers do with the suggestions. It cannot prove that real researchers narrow; it tests whether a design change widens what the assistant offers.
4. LLM judges are not human experts; they may favour LLM-style ideas. Structured blinding reduces but does not remove this.
5. Generator models may have seen the real papers in training, which could inflate their overlap with human methods.
6. The primary dose is measured, not assigned: cells that took up LLM-style vocabulary faster may differ in other ways (for example, more second-language authors using AI only for editing). The dose DiD removes fixed cell differences and common time shocks, but not trends that happen to track the dose. The placebo date and pre-trend test check this partly.
7. Idea summaries are written by an LLM, which may itself make texts look more alike. The same summariser is applied to pre- and post-ChatGPT papers, so a uniform squeeze cancels out in the DiD, but a squeeze that differs by period (for example, if the summariser rewrites AI-polished abstracts differently) would not.
8. Preprint servers differ in coverage and abstract availability in OpenAlex (many SSRN and OSF records have no abstract), and their mix shifts over time. Server shares are covariates, and server-by-server results are a robustness check.
```

## 7. Deviations log

```text
Any change after freezing is listed in prereg/OSF_preregistration.md (section 7) with date, reason and the new config SHA-256, and reported as an OSF registration update. No deviations at registration.
```


---

## Tick boxes and choices (KEYUR decides; recommendations given)

OSF Preregistration template, version 4 (checked 2026-11-28). It replaced the older boxes "Existing data" and "Study type (one choice)". The mapping from the sections above to each box is in scripts/build_osf_responses.py, and the exact text sent to OSF is in docs/osf_draft_responses.json.

| OSF question | Recommended answer | Why |
|---|---|---|
| Foreknowledge of data or evidence | "Data exists but the authors have not observed it yet" | The confirmatory fields have not been downloaded or analysed. The two pilot fields were, and they are excluded and explained in the box below it. |
| Study type (multi-select) | "Quasi-experimental design" and "Simulation study" | Study 1 is a difference-in-differences; Study 2 runs open-source models on existing questions, with no human participants. |
| Intention for causal interpretation | "Indirect inference" | Study 1 is observational with a measured dose, so it cannot isolate the effect (limitations 1 and 6). Study 2's prompt comparison is direct, and the box text says so. |
| Blinding (multi-select) | "Subjects will not be aware ..." and "Researchers or observers who code or interpret data ... will not be aware ..." | The subjects are models, and judges never see the arm or model; the first analysis runs on shuffled treatment. |
| Embargo | Make public now, or embargo up to 4 years | Public now is more credible; embargo hides the design until you publish. |
| Licence | CC BY 4.0 | Matches the data licence in the repo. |

## Files to upload to the OSF registration

1. prereg/OSF_preregistration.md
2. prereg/FREEZE.json (made by `make freeze` after `make pin`; holds the bundle hash)
3. config/study.yaml, config/model_pins.json, config/pilot_holdout_fields.json
4. src/monoculture/experiment/prompts.py (SHA-256 bbf21136339bc87a70134dd551bb53be98eddc8d14350b914297b142e73bfaf5)
5. docs/power_v04/ (power_summary.csv, power_sims.csv, power_manifest.json, false_positive_check.json)
6. The code zip monoculture-alarm-v0.4.3.zip and its .sha256 file
7. pilot2/exploratory_report/ and the pilot sample SHA256SUMS.txt

## Summary box (fill the bundle hash after `make freeze`)

```text
Preregistration of The Monoculture Alarm (v0.4.3). Primary test: LLM-dose difference-in-differences on idea diversity (Vendi score) of preprints from six servers, 2018 to 2026, from a dated OpenAlex snapshot. Secondary: country-access DiD, gated by a first-stage test. Study 2: computational experiment with open-source LLM assistants. Frozen bundle SHA-256: [paste from prereg/FREEZE.json]. Code zip SHA-256: [paste from monoculture-alarm-v0.4.3.zip.sha256]. Prompts SHA-256: bbf21136339bc87a70134dd551bb53be98eddc8d14350b914297b142e73bfaf5. Licence: CC BY 4.0.
```
