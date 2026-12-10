# Monoculture Alarm. Run `make help`.
PY ?= python3
RUN = PYTHONPATH=src $(PY) -m monoculture

help:
	@echo "make install   install Python packages"
	@echo "make test      unit tests (1 min)"
	@echo "make demo      whole pipeline offline on fake data + mock LLM (3 min)"
	@echo "make validate  check the DiD finds a planted effect and no false one"
	@echo "make power     power analysis for the preregistration"
	@echo "make pin      record exact model versions (do this right before freeze)"
	@echo "make freeze    SHA-256 freeze of prereg+config+code (BEFORE real data)"
	@echo "make study1-blind  fetch -> embed -> extract -> summarize -> panel -> BLIND did + multiverse + report"
	@echo "make unblind   after the blind report is checked and logged: real did -> multiverse -> index"
	@echo "make study2    exp-generate -> exp-judge -> exp-analyze"
	@echo "make meta      rebuild REPRODUCE.md + SHA256SUMS.txt (run before every commit)"
	@echo "make report    build reports/<time>/report.html + SHA256SUMS"
	@echo "make all       study1 + study2 + report"

install:
	$(PY) -m pip install -r requirements.txt pytest
test:
	$(PY) -m pytest -q tests
demo:
	$(RUN) demo
validate:
	$(RUN) validate
power:
	$(RUN) power --sims 100
pin:
	$(RUN) pin
freeze:
	$(RUN) freeze
study1-blind:
	$(RUN) fetch && $(RUN) embed && $(RUN) extract && $(RUN) summarize && $(RUN) panel && $(RUN) did --blind && $(RUN) multiverse --blind && $(RUN) report
unblind:
	$(RUN) did && $(RUN) multiverse && $(RUN) index
study1: study1-blind unblind
study2:
	$(RUN) exp-generate && $(RUN) exp-judge && $(RUN) exp-analyze
meta:
	$(PY) scripts/build_reproduce.py
report:
	$(RUN) report
all: study1 study2 report
.PHONY: meta help install test demo validate power pin freeze study1 study1-blind unblind study2 report all
