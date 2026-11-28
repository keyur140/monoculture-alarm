# The Monoculture Alarm: Exploratory Holdout Pilot Report (Run 2)

**Study 1 pilot on real data, run before preregistration**

**Author:** KEYUR SHAILESHKUMAR PATEL ([ORCID 0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X))

1. MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK
2. Independent researcher

_Conducted independently; not an official Brunel University London project._

Date of run: 2026-11-06, 21:55 UTC. Status: **EXPLORATORY**. This is not a confirmatory result. The two fields used here, Neuroscience and Physics and Astronomy, are **excluded from the confirmatory study** (`config/pilot_holdout_fields.json`). This report covers **pilot run 2**, the single reported pilot run. Run 1 is disclosed in section 2.

---

## 1. Summary

We ran the revised Study 1 pipeline (code v0.3) once on 98,495 real arXiv and bioRxiv papers from two held-out fields, 2018 to 2026, using the preregistered embedding model `BAAI/bge-base-en-v1.5`. There were four main results.

1. **The first-stage pass test failed.** Under the revised design, the country-access DiD counts only if access-country papers took up LLM-style vocabulary faster than restricted-country papers (one-sided p < .05). They did not: β = −0.68 SD (access minus restricted; 95% CI −2.12 to 0.75; one-sided p = 0.82). The restricted group rose *more*, as in run 1. By the rule written before this run, the **headline therefore moves to the LLM-dose design**.
2. **The headline (dose) estimate is null.** Dose-design β for Vendi diversity = +0.04 SD per unit of LLM-marker dose (95% CI −0.06 to 0.14; Webb wild-bootstrap p = 0.38). No dose secondary metric was near significance (all p > 0.28).
3. **The country DiD, reported for transparency only, is not interpretable.** Its primary estimate was +0.14 SD (p_wild = 0.20). Positive means the access group became relatively *more* diverse, the opposite of the "alarm" direction. Unlike run 1, its pre-trend (p = 0.98) and placebo (p = 0.83) checks were clean. But it failed its gate, so it is not read causally.
4. **Diversity fell in both fields after 2022.** The Idea Diversity Index (BGE Vendi, 2018 to 2022 mean = 100) fell from 98.9 in 2022 to 91.3 in 2026 in Physics and Astronomy, and from 101.4 to 95.1 in Neuroscience. This is descriptive. It matches the "alarm" pattern, but the pilot cannot say whether AI caused it (section 6).

**What this means for the real study.** The revised design ran end to end with the preregistered embedder. The gate worked as intended, and the country-access contrast again looks unusable in these two fields. Pilot p-values are optimistic: a simulation (`docs/VALIDATION.md`) showed that subfield cells give about 25% false positives at α = .05, so the few "significant" secondary results here should not be trusted.

---

## 2. Run 1 (superseded) and why there is a run 2

Before this run, an earlier exploratory pilot (**run 1**, 2026-11-06 16:22 UTC) used the original design and an offline TF-IDF/LSA embedding, because HuggingFace was blocked on that machine. It suggested design problems: the restricted group adopted LLM-style vocabulary at least as fast as the access group, its pre-trends differed, and its cells were small. The design was revised because of run 1 (section 4), and the PI decided that only one pilot run would be reported. Run 1's results are **not reported here** and were not used to choose any setting after the revision. Its full outputs, report and hashes are archived unchanged as `pilot_report_run1_superseded/` and `pilot/` in code v0.2, so anyone can check them. No other pilot runs were made. A code check of run 2's script ran on a *synthetic* copy of the sample (dates and countries randomly permuted across papers, TF-IDF), which was not analysed and has no results to report.

---

## 3. Data

**Source.** OpenAlex parquet snapshot, release 2026-10-14 (`s3://openalex/data/parquet/works`). This is the same saved sample as run 1.

**Selection.**
- Pass 1 scanned all 1,898 snapshot files and found 194,974 candidate works in the two fields, 2018 to 2026.
- Pass 2 kept works whose primary source is *arXiv (Cornell University)* or *bioRxiv (Cold Spring Harbor Laboratory)*, and capped the sample at 8,000 per field-year (seeded random, seed 20261025), giving 99,916 records.
- We dropped works with abstracts of 50 characters or fewer and non-English works, leaving **98,495 papers** (arXiv 76,848; bioRxiv 21,647). Run 2 uses all of them. Run 1's hand-picked 5-subfield subset is no longer used, and subfields now enter or drop out by a fixed minimum cell size.

**Papers per field and year:**

| Year | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026* |
|---|---|---|---|---|---|---|---|---|---|
| Neuroscience | 1,295 | 1,878 | 2,217 | 2,236 | 2,312 | 2,777 | 3,326 | 4,991 | 6,651 |
| Physics and Astronomy | 7,704 | 7,536 | 7,741 | 7,941 | 7,954 | 7,984 | 7,981 | 7,975 | 7,996 |

\*2026 runs to the snapshot date (mid-October).

**Country groups** (all-authors rule; restricted list CN, RU, IR, KP, SY, CU, BY, VE, HK, MO; mixed teams excluded): 54,630 access, 6,867 restricted, and 36,998 (37.6%) excluded as mixed or with no country information. 67.0% of papers had any author-country information.

**Embeddings.** `BAAI/bge-base-en-v1.5` (HuggingFace revision `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a`, sentence-transformers 6.2.0, torch 2.15.0, CPU), on text `title + ". " + abstract`, max 512 tokens, L2-normalised, 768 dimensions. The vectors were computed once, before the run, and saved as a cache keyed by work ID and the SHA-256 of the exact text. The run's embed stage reused all 98,495 vectors and computed none (`precomputed_hits = 98,495`, `computed_now = 0`). The stage's output hash equals the cache hash.

---

## 4. Analysis as run

The pipeline code is the same code that will run the confirmatory study (v0.3). Run 2 used the revised design, which was fixed before the run:

| Setting | Run 1 (superseded) | Run 2 (this report) | Confirmatory plan |
|---|---|---|---|
| Embedding | TF-IDF + LSA, 256 dims | **BGE base v1.5** | BGE base v1.5 |
| First-stage pass test (gate) | none | **yes**: country DiD is headline only if access − restricted marker uptake > 0, one-sided p < .05; otherwise the dose design is headline | yes |
| Unit / cluster | 5 hand-picked subfields | **all subfields meeting the minimum cell size**; clustered on subfield | field cells, clustered on field (subfield cells as robustness) |
| Period | year | year | year |
| Cell size n (min) | 40 (40) | **50 (50)** | 100 (100) |
| Composition covariates | none | **mean log team size, share bioRxiv, log cell size** | same |
| Wild bootstrap weights | Rademacher | **Webb six-point**, 999 reps, null imposed | same |
| Papers | 82,092 (subset) | **98,495 (full saved sample)** | every matching work, no cap |
| Method extraction | lexicon | lexicon (no LLM) | open-source LLM |

The model was `y_ct = α_c + γ_t + β·(Access × Post) + δ'X_ct + ε`. Cell c is subfield × group, t is the year, and Post means 2023 or later (treatment start 2022-12-01). The outcome is in pre-period SD units. The primary window is 2018 to 2024. The dose design replaces Access × Post with each subfield's measured rise in LLM-marker rate × Post.

**Pilot-only limits.** With only two fields, field-level cells would give two clusters and no valid inference, so the pilot must use subfield cells. The simulation in `docs/VALIDATION.md` found that subfield cells clustered on subfield reject a true null about **25%** of the time at α = .05, against 5% for field cells. Pilot p-values are therefore optimistic.

**Panel.** 273 subfield × group × year cells existed. 48% were below the minimum size of 50, mainly restricted-country cells (median restricted cell 13 papers, against 130 for access). This left 142 cell-years across 12 subfields. Only **6 subfields** had a restricted-country series (Astronomy and Astrophysics; Atomic and Molecular Physics, and Optics; Cognitive Neuroscience; Condensed Matter Physics; Nuclear and High Energy Physics; Statistical and Nonlinear Physics). In the primary window this gives 18 cell series, 12 clusters and 110 cell-years.

---

## 5. Results

### 5.1 Trends by group

![LLM-style vocabulary and Vendi diversity by country group](fig_groups.png)

Raw means over the 6 subfields that have both groups, with no covariate adjustment. *Left:* LLM-style "marker" words (for example "delve", "intricate", "meticulously") per 1,000 words. The restricted group was already drifting up from 2020 and rises more after 2022, peaking in 2025. *Right:* mean Vendi score (effective number of distinct ideas in 50 papers, BGE space). Both groups decline across the whole period. The restricted group starts higher and falls faster, crossing below the access group from 2024.

### 5.2 First-stage pass test (gate)

| Test | β (SD) | 95% CI | one-sided p | Verdict |
|---|---|---|---|---|
| Access − restricted rise in LLM-marker rate | **−0.681** | [−2.115, 0.753] | 0.824 | **FAILED**, so the headline is the dose design |

### 5.3 Headline: LLM-dose design

| Test | Outcome | β (SD) | 95% CI | p (cluster) | p (wild, Webb) |
|---|---|---|---|---|---|
| **Headline** | Vendi | **+0.041** | [−0.062, 0.144] | 0.433 | **0.376** |
| Secondary | Mean pairwise distance | −0.014 | [−0.104, 0.076] | 0.755 | |
| Secondary | Dispersion | −0.025 | [−0.111, 0.061] | 0.570 | |
| Secondary | Cluster entropy | −0.034 | [−0.096, 0.028] | 0.282 | |
| Secondary | Topic Hill-1 | −0.001 | [−0.040, 0.039] | 0.968 | |
| Secondary | Method richness (rarefied) | −0.039 | [−0.303, 0.226] | 0.774 | |

18 cell series, 12 clusters, 110 cell-years. Under the preregistered decision rule this is a **null**: subfields whose LLM-style vocabulary rose more did not lose more idea diversity.

### 5.4 Country-access DiD (not interpretable; gate failed)

| Test | Outcome | β (SD) | 95% CI | p (cluster) | p (wild, Webb) |
|---|---|---|---|---|---|
| Primary | Vendi | +0.138 | [−0.061, 0.337] | 0.173 | 0.200 |
| Secondary | Mean pairwise distance | +0.166 | [0.011, 0.320] | 0.036 | |
| Secondary | Dispersion | +0.168 | [0.010, 0.326] | 0.037 | |
| Secondary | Cluster entropy | +0.105 | [−0.171, 0.381] | 0.454 | |
| Secondary | Topic Hill-1 | +0.007 | [−0.100, 0.114] | 0.900 | |
| Secondary | Method richness (rarefied) | −0.022 | [−0.559, 0.515] | 0.935 | |
| Placebo (fake date 2020-12-01) | Vendi | +0.029 | [−0.239, 0.297] | 0.831 | |
| Full window (to 2026) | Vendi | +0.248 | [0.067, 0.428] | 0.007 | |
| Pre-trend (differential linear trend) | Vendi | +0.001 SD/year | | 0.980 | |

β > 0 means the access group became relatively *more* diverse than the restricted group. Two secondary metrics and the full window pass p < .05 on cluster SEs. Given the failed gate, the 25% false-positive rate of subfield cells, and no wild-bootstrap p for these rows, they are not evidence of an effect.

![Event study](fig_did.png)

Event study for the country DiD, relative to 2022. The pre-period points (2018 to 2021) sit close to zero, matching the clean pre-trend test. 2023 is +0.09 and 2024 is +0.25 SD (95% CI 0.07 to 0.44).

### 5.5 Multiverse (country design, 96 specifications)

![Specification curve](fig_spec_curve.png)

| Specifications | Median β (SD) | Share negative | Share negative and p < .05 | Share positive and p < .05 | Expected by chance, each side |
|---|---|---|---|---|---|
| 96 | +0.172 | 17.7% | 2.1% | 33.3% | 2.5% |

Median β by metric: Vendi +0.23, mean pairwise distance +0.23, dispersion +0.24, cluster entropy +0.05, topic Hill-1 +0.13, method richness +0.09. Median β by window: primary +0.12, full +0.22. The 2 negative-and-significant specifications are both method richness. The multiverse belongs to the country design, which failed its gate, so it describes that design's sensitivity rather than an effect of AI.

### 5.6 Idea Diversity Index (descriptive)

![Idea Diversity Index](fig_index.png)

BGE Vendi index per field (all papers, any country; 2018 to 2022 mean = 100):

| Field | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026* |
|---|---|---|---|---|---|---|---|---|---|
| Neuroscience | 98.1 | 100.7 | 100.3 | 99.4 | 101.4 | 100.0 | 100.9 | 96.8 | 95.1 |
| Physics and Astronomy | 101.1 | 101.0 | 100.0 | 99.1 | 98.9 | 97.9 | 96.7 | 95.3 | 91.3 |

Physics and Astronomy declines steadily from 2019 and faster after 2022. Neuroscience is flat to 2024 and then drops in 2025 and 2026, the same years its paper count nearly doubles (section 3).

### 5.7 Feasibility checks

| Check | Value |
|---|---|
| Papers analysed (English, with abstract, 2 fields) | 98,495 |
| Papers with any author-country information | 67.0% |
| Access / restricted / excluded | 54,630 / 6,867 / 36,998 (37.6%) |
| Panel cells (subfield × group × year) | 273 (48.0% below minimum size 50) |
| Smallest / median cell | 1 / 56 papers |
| Subfields with a restricted-country series | 6 of 12 |
| Lexicon method-extraction hit rate | 27.8% |
| BGE cache reuse | 98,495 hits, 0 computed in the run |
| Pipeline stages completed | ingest, embed, extract, panel, DiD, multiverse, index, report (all "ok") |

---

## 6. Interpretation and caveats

- **Gate.** For the second time, restricted-country papers show the larger rise in LLM-style vocabulary. Likely reasons are VPN and API access, domestic models such as Ernie, Qwen and DeepSeek, and heavier use of AI editing by authors writing in a second language. Without a less-exposed group, a country contrast has nothing to measure. The gate caught this, as designed.
- **Null dose result.** The dose design found no link between how much a subfield's vocabulary shifted and how much its diversity changed. With 12 clusters and n = 50 per cell, the pilot has little power, so this is "no evidence of an effect", not "evidence of no effect".
- **Optimistic p-values.** Subfield cells give about 25% false positives in simulation. All pilot p-values should be read with that in mind.
- **Descriptive decline.** The diversity index fell in both fields. Composition changes (Neuroscience volume, country-data coverage dropping to about 52% in 2025), the partial 2026 year and new AI-writing styles can all move the index without any change in research ideas.
- **Embedding.** BGE measures meaning more than wording, which fixes run 1's main measurement concern. It is still one model; a second embedder would test robustness.
- **Small restricted group.** Only 6 subfields had enough restricted-country papers per year, and the median restricted cell held 13 papers.
- **Sampling and coverage.** Physics was capped at 8,000 per year, so its cells are random samples. bioRxiv coverage through the snapshot's primary-location field is low.
- **Method extraction.** The lexicon found methods in 28% of abstracts, so method richness is noisy.

---

## 7. Implications for the confirmatory study (decisions for the PI)

These are suggestions. Each is the PI's call and, if adopted, must be entered in the preregistration before freezing.

1. **Expect the gate to fail.** Two pilot runs suggest the country contrast may fail its first stage in other fields too. The dose design is then the headline, so its power at field level deserves a check before freezing (`make power` with realistic cell sizes).
2. **Keep field cells primary.** The pilot needed subfield cells, but the simulation supports field cells for the confirmatory test.
3. **Window.** Keep 2018 to 2024 as primary. The 2025 coverage dip and the 2026 partial year make later data less reliable.
4. **Second embedder.** Consider a preregistered robustness check with a second open model (for example `allenai/specter2_base`).

---

## 8. Provenance

| Item | SHA-256 |
|---|---|
| Pilot sample, field level (98,495 papers) `works_pilot_sample.parquet` | `6e54198ef0e19e99feafd42d7fba2e6b980bc3e34d73ef320ebe9cebdc7c7166` |
| Snapshot candidate list (194,974 rows) `matches.jsonl` | `90ae894831e7b20295a9d07f8d80cdd0634708c7d04640c16c73708f0671eee7` |
| BGE vectors `bge_vectors.npy` (= run `embeddings.npy`) | `0a64db3385a5ce5e1fa6c6dc3e68264f0b59b412f3c84a7f45de3f0fefdd11a5` |
| BGE index `bge_index.parquet` (= run `embeddings_index.parquet`) | `abc4e7f9c96a7403f7e3f5477206a521a1ece21f3845e7202829a5b8e4813774` |
| Run works file `pilot2/data/works.parquet` | `426d44d047cca7a7be831d0b5e0ed13c428c4490dedf55b63198b72d1cd85612` |
| Extractions `extractions.parquet` | `170fb84881a3bd60456d66f4751a75db4a269ea692bf6e452734844c647640c2` |
| Panel `panel.csv` | `ca3cdc96f9e8a8cf1d48d4c9866fcc65ab6711dc978cfe52d5fe9ad2c43a5065` |
| DiD results `did_results.json` | `a2f72b6ddf5dc75580c3ce8dfb193faf7e79370bd2af7e2acf7ed1f9b65f37ca` |
| Idea Diversity Index `idea_diversity_index.csv` | `9843c1dd8422196daf6e353310680119a1d4545607b7827090835fc3ffb1ce65` |
| Run config (all stages) | `6d0a076e14f5…` (full hash in each `manifest.json`) |
| Source `config/study.yaml` (v0.3) | `1737f836ae9a477307c190fda6f65d5b6b49ca51b3fb1e61456645cb503449aa` |
| Pipeline code (v0.3) | `c9139eeb08db…` (full hash in each `manifest.json`) |
| Code bundle `monoculture-alarm-v0.3.zip` | `0be661b99e31d880554b88c947da53fcd3d5eca795589e2cab99d80877f0a078` |

Run IDs (each folder has `manifest.json` with every input and output hash; `pilot2/runs/LEDGER.jsonl` lists them all):
`20261106T215550Z_pilot_ingest_80bf`, `20261106T215556Z_embed_8dba`, `20261106T215602Z_extract_24ee`, `20261106T215609Z_panel_0a07`, `20261106T215629Z_did_a0f2`, `20261106T215649Z_multiverse_6359`, `20261106T215717Z_index_43f5`.

Command (from the project root): `MONO_DATA_DIR=pilot2/data MONO_RUNS_DIR=pilot2/runs python scripts/run_pilot2.py --sample pilot_sample/works_pilot_sample.parquet --bge-vectors pilot_sample/bge_vectors.npy --bge-index pilot_sample/bge_index.parquet`

Software: Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1, scikit-learn 1.9.1, statsmodels 0.15.0, sentence-transformers 6.2.0, torch 2.15.0. Master seed 20261025. The BGE vectors were built by `bge_chunks.py` (saved with the sample, with `bge_meta.json`). `fig_groups.png` was drawn from `panel.csv` by `fig_groups.py`. The other figures come straight from the run outputs.

---

_Cite as:_ KEYUR SHAILESHKUMAR PATEL (2026). *The Monoculture Alarm: exploratory holdout pilot report, run 2.* Version 0.3.1. ORCID https://orcid.org/0009-0008-5261-043X. Code MIT; data and report CC BY 4.0.
