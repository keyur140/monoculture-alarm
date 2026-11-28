# Pipeline validation (done before any real data)

A method that cannot find a known effect, or that finds effects that are not there, cannot be trusted on real data. So the pipeline was tested on simulated corpora where the truth is known. Re-run any time with `make validate` (results in `runs/*_validate/outputs/validation.json`).

## Simulated corpus
`src/monoculture/simulate.py` builds ~100k fake papers: 10 fields, each with 30 sub-topics in a 64-dimensional embedding space, two country groups ("access" with US/DE/GB authors, "restricted" with CN/RU authors, plus 8% mixed teams that must be excluded), half-years 2018H1 to 2026H1, a common time drift, and LLM-style words ("delve") that rise after Dec 2022 (more in the access group).

**Planted effect:** after Dec 2022, 30% of access-group papers are pulled toward their field's single most popular direction (a "monoculture"). **Null:** same corpus, no pull.

## Results (seed 11, wild bootstrap 199 reps)

| Scenario | DiD beta (SD units) | 95% CI | p (wild bootstrap) | Pre-trend p | Placebo p |
|---|---|---|---|---|---|
| Planted narrowing | -1.92 | [-2.24, -1.61] | 0.005 | 0.75 | 0.43 |
| No effect | -0.06 | [-0.33, 0.21] | 0.65 | 0.98 | 0.24 |

All five checks passed: planted effect detected; null not rejected; placebo (fake Dec 2020 date) null; no false pre-trend; first stage (LLM vocabulary) positive.

## Bugs this caught during development
- A joint Wald pre-trend test on all lead coefficients was invalid with few clusters (more restrictions than clusters), and wrongly flagged pre-trends even in the null simulation. Replaced with a 1-df differential linear pre-trend test, which now behaves correctly.
- Real-paper methods were first extracted with a different procedure from the AI proposals' methods. Fixed so both pass through the same structure-then-extract steps.
- Real papers' methods are part of the corpus they are compared against, so they could never look rare. Fixed with a leave-one-out count for the human arm.
- Method rarity used exact name matches, so slightly reworded AI method names looked "rare". Fixed with fuzzy matching against the corpus.

## Unit tests (`make test`)
Vendi score = 1 for identical items and = n for orthogonal items; mean pairwise distance; Hill numbers; rarefaction; Krippendorff's alpha = 1 under perfect agreement; Holm correction; method-name normalisation and fuzzy frequency; DiD recovers a planted effect and not a null one.

## Power analysis
See `runs/*_power/outputs/power_summary.csv` (`make power`). Effect size = share of post-period access papers pulled toward the popular direction.

| Share of post-2022 access papers pulled | Mean DiD beta (SD) | Power at alpha .05 |
|---|---|---|
| 0% (no effect) | -0.06 | 5% (= false-positive rate, correctly calibrated) |
| 5% | -0.14 | 5% |
| 10% | -0.60 | 100% |
| 20% | -1.39 | 100% |

20 simulations per effect size, 10 fields, sandbox run of 25 Oct 2026. The design reliably detects a shift of about 0.5 SD or larger and misses shifts of about 0.15 SD. The real data has about 26 fields, which should improve power. Rerun `make power` (100 simulations) before submitting.

## v0.3 design check (2026-11-06, after pilot run 1)

Simulated corpora (10 fields, yearly periods, cell n = 100, composition covariates, Webb wild bootstrap with 199 reps; null seeds 1 to 20, effect seeds 1 to 6; script `scripts/check_false_positives.py`):

| Design | Planted effect | Runs | Rejected at .05 (wild p) | Mean β (SD) |
|---|---|---|---|---|
| Field cells, clustered on field (**chosen**) | none | 20 | 5% | +0.03 |
| Field cells, clustered on field (**chosen**) | 0.30 | 6 | 100% | −2.25 |
| Subfield cells, clustered on subfield (rejected) | none | 12 | 25% | +0.05 |
| Subfield cells, clustered on parent field (rejected) | none | 12 | 25% | |

Subfield cells inflate false positives because subfields of one field share shocks. They are kept only as a robustness check. In the pilot (2 fields only) subfield cells are unavoidable, so pilot p-values are optimistic.

Bug fixes in v0.3: yearly period labels are read as text (were parsed as integers); the multiverse "transition" option now also drops 2023 when periods are years; the simulator now gives papers subfields. The unit test's null check now uses three simulated corpora instead of one, because a single corpus rejects by chance about 1 time in 20 (seed 3 does under yearly periods).

## v0.4 power and false-positive check (2026-11-14)

Primary test = LLM-dose DiD, split-sample dose, composition covariates, yearly periods, field cells. Simulated data only; no real data were used.

**Power** (`make power --sims 50`, 24 fields, cluster-robust p; `docs/power_v04/`):

| Planted narrowing | Mean β (SD) | Power at .05 | Runs "equivalent to zero" (TOST ±0.2 SD) |
|---|---|---|---|
| none | −0.00 | 6% | 72% |
| 5% | −0.09 | 26% | 52% |
| 10% | −0.24 | 84% | 2% |
| 20% | −0.55 | 100% | 0% |

**False positives with the preregistered inference** (`scripts/check_false_positives.py`, 10 fields, Webb wild bootstrap 199 reps; `docs/power_v04/false_positive_check.json`):

| Planted effect | Runs | Rejected, wild p | Rejected, cluster p |
|---|---|---|---|
| none | 20 | 5% | 10% |
| 0.30 | 6 | 83% | 100% |

With few clusters the plain cluster-robust p is too liberal (10% false positives with 10 clusters), which is why the wild bootstrap p is the preregistered test.

New unit tests: equivalence verdicts, blind shuffling keeps values but moves them between cells, split sample keeps dose and diversity papers separate. The snapshot fetcher was tested on 3 real files of the 2026-10-14 OpenAlex snapshot (5,178 matches, 2,847 works with abstracts, all six servers present).
