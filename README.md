<p align="center">
  <img src="https://raw.githubusercontent.com/keyur140/keyur140/main/assets/kp26-banner.png" alt="KP26 Research Lab — Keyur Patel" width="720"></p> <p align="center"><img src="https://capsule-render.vercel.app/api?type=waving&color=0:00B894,50:008A17,100:0072B2&height=150&section=header&text=The%20Monoculture%20Alarm&fontColor=ffffff&fontSize=44&desc=Is%20AI%20quietly%20making%20all%20of%20science%20think%20alike%3F&descSize=15&descAlignY=72" alt="The Monoculture Alarm" width="100%"/>
</p>

# 🌱 The Monoculture Alarm

**A KP26 Research Lab project**

**Is AI quietly making all of science think alike?**

Preregistered on OSF on 28 November 2026: https://osf.io/wvuc7/ (DOI [10.17605/OSF.IO/WVUC7](https://doi.org/10.17605/OSF.IO/WVUC7)), frozen kit v0.4.3, bundle SHA-256 `a1eceb4384b81c71ae48367dbf92f2fc52f01bd026943cba26ebe49fb67824ff`. The full code, pilot data and docs are archived at https://doi.org/10.17605/OSF.IO/9R2KG.

[![status](https://img.shields.io/badge/status-preregistered%20on%20OSF-brightgreen)](https://osf.io/wvuc7/)
[![DOI](https://img.shields.io/badge/DOI-10.17605%2FOSF.IO%2FWVUC7-blue)](https://doi.org/10.17605/OSF.IO/WVUC7)
[![archive](https://img.shields.io/badge/OSF%20archive-code%20%2B%20pilot%20data-blue)](https://osf.io/9r2kg/)
[![tests](https://github.com/keyur140/monoculture-alarm/actions/workflows/tests.yml/badge.svg)](https://github.com/keyur140/monoculture-alarm/actions/workflows/tests.yml)
![version](https://img.shields.io/badge/version-0.5.0-blue)
![license code](https://img.shields.io/badge/code-AGPL--3.0%20%2B%20commercial-green)
![license data](https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey)
![python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![models](https://img.shields.io/badge/models-open--source%20only-purple)
![tests](https://img.shields.io/badge/tests-11%2F11%20pass-brightgreen)
![prereg audit](https://img.shields.io/badge/prereg%20audit-75%2F75%20pass-brightgreen)
[![Zenodo DOI](https://zenodo.org/badge/1435973917.svg)](https://zenodo.org/badge/latestdoi/1435973917)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/keyur140/monoculture-alarm/badge)](https://scorecard.dev/viewer/?uri=github.com/keyur140/monoculture-alarm)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/18004/badge)](https://www.bestpractices.dev/projects/18004)

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) ([ORCID 0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X))
1. MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK
2. Independent researcher

_Conducted independently; not an official Brunel University London project._
_KP26 Research Lab is the author's personal research name. It is not a registered company._
**Lab contact:** kp26.research.lab@gmail.com

---

## ✨ In plain words

Millions of researchers now use AI chatbots to help write and plan their work. If everyone asks the same few assistants for ideas, science could slowly drift toward the same few ideas: a **monoculture**. Nobody has measured this properly yet.

This project measures it, with two studies that are fully computational (no human participants), run only on open-source models and free public data, and **preregistered before the confirmatory data are looked at**:

| | Study 1: real papers | Study 2: AI assistants |
|---|---|---|
| **Question** | Did fields that took up AI-style writing faster lose more idea diversity? | Do assistants offer narrow ideas, and can a better assistant widen them without losing quality? |
| **Data** | Preprints from arXiv, bioRxiv, medRxiv, OSF Preprints (incl. PsyArXiv), SSRN, ChemRxiv, 2018 to 2026, from a dated OpenAlex snapshot | 300 research questions from real pre-2022 papers; 3 open model families × 3 assistant styles × 5 proposals |
| **Design** | Difference-in-differences on LLM "dose" (primary); blocked-country access (secondary, gated) | Paired comparison: *standard* vs *diversity-charter* vs *anti-monoculture* assistant |
| **Main measure** | Vendi score (effective number of distinct ideas) | Vendi score, rare-method use, novelty, judged quality |

**Current status (28 Nov 2026):** the design, code and analysis plan are finished and audited. The confirmatory study has **not** been run yet. The only results so far come from a small, clearly labelled exploratory pilot on two fields (see [Pilot](#-pilot-exploratory-disclosed)). Those two fields are left out of the real study.

---

## 🗺️ How it works

```mermaid
flowchart LR
    A[(Dated OpenAlex<br/>snapshot)] --> B[Fetch preprints<br/>6 servers, 2018-2026]
    B --> C[Embed abstracts<br/>normal + de-styled]
    B --> D[LLM idea summaries<br/>150 per cell]
    B --> E[Extract methods]
    C --> F[Panel: field x country group x year]
    D --> F
    E --> F
    F --> G{{Blind run<br/>treatment shuffled}}
    G -->|check, post hash| H[Unblind once]
    H --> I[DiD + equivalence test<br/>+ 96-spec multiverse]
    I --> J[[Report + SHA-256 manifest]]
    I --> K[(Idea Diversity Index<br/>open dataset)]
```

```mermaid
flowchart TB
    P[Preregistration frozen<br/>SHA-256 of prereg, config, code, prompts, model pins] --> S1
    P --> S2
    subgraph S1 [Study 1: field data]
      D1[Primary H1: LLM dose x post-2022] --> V1[effect / equivalent / inconclusive<br/>SESOI 0.2 SD]
      D2[Secondary: country access DiD] -. only if gate passes .-> V1
    end
    subgraph S2 [Study 2: assistant experiment]
      Q[300 questions] --> M[3 open models x 3 assistant styles x 5 proposals]
      M --> R[Neutral rewrite, blind judging by 2 judges]
      R --> T[Holm-corrected paired tests<br/>quality non-inferiority, margin 0.5]
    end
```

---

## 🏁 Benchmarks this project releases

Two outputs are built to be reused by others as benchmarks.

1. **Idea Diversity Index** (`src/monoculture/index.py`, CC BY 4.0). A field × year table of idea diversity (Vendi and the secondary metrics) for every field on six preprint servers since 2018, with sample sizes and hashes. Anyone can track whether a field is narrowing, or test their own explanations against it.
2. **Assistant Idea-Diversity Benchmark** (Study 2, `src/monoculture/experiment/`). A fixed set of 300 research questions with the real papers' approaches as a reference, a neutral rewrite step, and scoring for diversity, rare-method use, novelty and quality. Any model or prompt can be scored against the *standard*, *diversity-charter* and *anti-monoculture* baselines. All prompts are in `prompts.py` (its SHA-256 is in the preregistration).

Neither benchmark has numbers yet, because both come from the confirmatory run. Nothing here is a leaderboard until then.

---

## 🔬 Pilot (exploratory, disclosed)

Two fields (Neuroscience; Physics and Astronomy) were downloaded for a pilot before registration. They are **excluded** from the confirmatory study (`config/pilot_holdout_fields.json`). Run 1 is archived as superseded; run 2 is the one reported.

Run 2 (98,495 papers, BGE embeddings):
- **First-stage check failed.** Papers from blocked-country authors picked up LLM-style words *more*, not less (β = −0.68 SD, one-sided p = 0.82). So the country comparison cannot be used as the main test, and it became the gated secondary test.
- **Dose test: null.** Vendi β = +0.04 SD (95% CI −0.06 to 0.14), wild-bootstrap p = 0.38.

This is a small pilot and says nothing firm either way. Report: `pilot2/exploratory_report/EXPLORATORY_PILOT_REPORT.html`.

## 📊 Is the design strong enough? (simulation)

Simulated corpora with a known effect, 24 fields, 50 simulations per row, primary dose test (`docs/power_v04/`):

| Planted narrowing (share of post-2022 papers pulled to the field's most popular idea) | Mean β (SD units) | Power (p < .05) | Share called "equivalent to zero" (±0.2 SD) |
|---|---|---|---|
| none (null) | −0.00 | 6% | 72% |
| 5% | −0.09 | 26% | 52% |
| 10% | −0.24 | 84% | 2% |
| 20% | −0.55 | 100% | 0% |

So the study is well powered for effects of about 0.25 SD and larger, and effects below about 0.1 SD are likely to be missed.

False-alarm check with 10 fields: the Webb wild bootstrap rejected a true null 5% of the time (cluster SEs alone: 10%), which is why the wild bootstrap p is the preregistered one.

---

## 🚀 Quick start

**Full step-by-step rebuild, with every model digest, seed and hash: [`REPRODUCE.md`](REPRODUCE.md).** Every file's SHA-256 is in [`SHA256SUMS.txt`](SHA256SUMS.txt).

```bash
# Python 3.10+
make install                 # pip install -r requirements.txt
make test                    # unit tests, ~1 min
make demo                    # whole pipeline on fake data + mock LLM, ~3 min
                             # -> reports/<time>/report.html  (marked DEMO)
python scripts/audit_prereg.py   # does the preregistration say exactly what the code does?
```

If `make demo` finishes and the report says all validation checks passed, your install works.

## 🤖 Set up the open-source models

Install [Ollama](https://ollama.com) (or vLLM), then pull the models named in `config/study.yaml`:

```bash
ollama pull qwen2.5:14b-instruct     # extractor + generator B
ollama pull llama3.1:8b-instruct-q4_K_M   # generator A
ollama pull mistral-nemo:12b         # generator C
ollama pull gemma2:27b               # judge A
ollama pull phi4:14b                 # judge B
cp .env.example .env                 # optional OpenAlex settings
```

Any OpenAI-compatible server works. Keep generators and judges from different model families.

## ▶️ Run the real study (in this order)

```bash
make power        # 1. power analysis (already done for v0.4: docs/power_v04/)
python scripts/audit_prereg.py   # 2. prereg matches config and code
make pin          # 3a. record exact model versions (HF commit, Ollama digests)
make freeze       # 3b. SHA-256 freeze of prereg + config + prompts + code + model pins
                  #     -> register on OSF with the bundle hash
make study1-blind # 4a. fetch -> embed -> summarize -> panel -> BLIND analysis
make unblind      # 4b. the real analysis, once
make study2       # 5. generate -> judge -> analyse
make report       # 6. report.html + report.md + SHA256SUMS.txt
```

**Rough run time** on one consumer GPU (e.g. RTX 4090): snapshot fetch 1 to 3 h, embeddings 8 to 16 h, idea summaries 12 to 24 h, method extraction 6 to 12 h, Study 2 10 to 20 h. Every LLM call is cached, so a crash just resumes.

**Hand check (do not skip):** after `extract`, open `runs/*_extract/outputs/VALIDATE_ME_extraction_sample.csv` and mark whether the extracted methods are right for each of the 200 papers. Report that accuracy in the paper.

## 🧾 What gets saved (audit trail)

```
runs/<timestamp>_<stage>/
   manifest.json      SHA-256 of the exact config, the code, every input and output;
                      package versions, platform, seed, duration
   config.yaml        exact config used (including any overrides)
   log.txt            full log
   outputs/           results, figures, CSVs, llm_calls.jsonl (hash of every LLM request + response)
runs/LEDGER.jsonl     one line per run, append-only
data/                 works.parquet, embeddings.npy, extractions.parquet, panel.csv, proposals, ratings
data/raw/openalex/    every raw API response (gzipped, named by its request hash)
data/llm_cache/       every LLM response, keyed by the SHA-256 of the full request
reports/<time>/       report.html, report.md, manifests.json, SHA256SUMS.txt
prereg/FREEZE.json    hashes fixed before data collection
```

Verify everything later with `sha256sum -c reports/<time>/SHA256SUMS.txt` (run from the project root). The report also says whether the config still matches the preregistered freeze.

## 📐 Methods in one page

**Diversity metrics.** Vendi score (effective number of distinct ideas, from the eigenvalues of the similarity matrix), mean pairwise cosine distance, dispersion, entropy over a fixed k-means codebook fit on *pre-period* papers only, Hill numbers of topics, rarefied method richness. Diversity depends on sample size, so every cell is subsampled to the same *n*.

**Study 1 model.** Primary: `y_ct = α_cell + γ_period + β·(Dose_c × Post_t) + δ'X_ct + ε`, where Dose is each cell's rise in LLM-style vocabulary and X are composition covariates (`did.primary_test: llm_dose`). Secondary: the same with binary Access instead of Dose, gated by a first-stage pass test. Outcome in pre-period SD units, SEs clustered by field, Webb wild cluster bootstrap p-values (valid with few clusters), event study, 1-df pre-trend test, placebo date (2020-12), first stage on LLM-style vocabulary ("delve", "intricate", ...), and a `field_early_late` design. Switch with `did.primary_test` and `field_data.design` in the config.

**Study 2.** 300 questions × 3 models × 3 conditions × 5 samples. All proposals and the real papers' approaches are rewritten into one neutral template before judging and embedding (blinding). Confirmatory tests are paired over questions, Holm-corrected; quality is tested for non-inferiority.

**Validation.** `make validate` simulates a corpus with a *known* narrowing effect and checks the pipeline finds it, finds nothing when there is no effect, and gives a null placebo and pre-trend. See `docs/VALIDATION.md`.

## ⚠️ Limitations

See section 6 of `prereg/OSF_preregistration.md`. In short: Study 1 is observational (the dose is measured, not assigned; VPN use and domestic LLMs blur the country groups); embedding diversity is a proxy for idea diversity; Study 2 measures what assistants offer, not what researchers do; LLM judges are not human experts.

## 🗂️ Layout

```
config/study.yaml               all settings
prereg/OSF_preregistration.md   OSF preregistration
scripts/audit_prereg.py         checks the prereg against config and code
docs/YOUR_DECISIONS.md          every research decision, with the reason
docs/VALIDATION.md              what was checked on simulated data
src/monoculture/                pipeline code (one module per stage)
src/monoculture/multiverse.py   specification curve over 96 analysis choices
src/monoculture/index.py        the open Idea Diversity Index dataset
src/monoculture/experiment/     Study 2 (prompts.py holds every prompt)
tests/                          unit tests + effect-recovery test
pilot2/                         exploratory pilot (disclosed, excluded fields)
```

## 🧠 Use of AI in this project

The author designed the study and made every research decision. An AI coding assistant (Claude, by Anthropic) helped write and test the code, draft documentation, and check that the preregistration matches the code. Every number in this repository comes from the project's own runs and files, and the author reviewed the work. Inside the study, open-source LLMs are research tools: they write neutral idea summaries, extract methods, generate proposals (Study 2) and judge them. Their exact versions are pinned and every call is logged with a hash.

## 📖 How to cite

> PATEL, KEYUR SHAILESHKUMAR (2026). *The Monoculture Alarm: is AI narrowing the ideas of science?* Version 0.5.0. KP26 Research Lab. ORCID: https://orcid.org/0009-0008-5261-043X. Preregistration: https://doi.org/10.17605/OSF.IO/WVUC7

Machine-readable citation: `CITATION.cff`.

## ⚖️ Licence

- **Code, version 0.5.0 and later:** GNU AGPL-3.0-only. Free for research, teaching and open-source use. If you run a changed version as an online service, you must share your changed source code with its users.
- **Paid option:** a commercial licence for closed products or paid services, from the author. See `COMMERCIAL.md`. Copyright and version notes: `NOTICE.md`.
- **Documents, reports, figures and data outputs** (including the Idea Diversity Index): CC BY 4.0.
- **Earlier versions stay MIT forever.** The version frozen in the OSF preregistration was released under MIT, and nothing here changes that. Files unchanged since then, including every file in `prereg/FREEZE.json`, can still be used under MIT.

| Version | File | SHA-256 |
|---|---|---|
| 0.4.3 | monoculture-alarm-v0.4.3.zip (on OSF: https://osf.io/9r2kg/) | d198177567bfae8fdb78f6ad028a434b5b1a15a5809202f5f2bb24bd2893c835 |

The licence change touches no method, config, prompt or frozen file, so it is not a deviation from the preregistration.
