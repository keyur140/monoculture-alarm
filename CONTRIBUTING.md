# Contributing

Thank you for your interest in The Monoculture Alarm.

- **The study is preregistered** (https://doi.org/10.17605/OSF.IO/WVUC7). Files listed in `prereg/FREEZE.json` are frozen. A change to any of them is a deviation and is logged in `prereg/OSF_preregistration.md` (section 7) with the date, reason and new hash.
- **Bugs and questions:** please open an issue using the templates.
- **Pull requests:** run `make test` and `python scripts/audit_prereg.py` before opening one. The CI runs both and checks that no frozen file changed.
- **Before every commit:** run `make meta` to rebuild `REPRODUCE.md` and `SHA256SUMS.txt`; CI fails if they are out of date.
- **Releases:** each GitHub release is archived by Zenodo with a new DOI. Before tagging, set the same version in `CITATION.cff` and `.zenodo.json` (CI checks they match), then run `make meta`.
- **Reproducing results:** see "Run the real study" in the README. Every run writes its config, code hash and logs to `runs/`.

Code from v0.5.0 is AGPL-3.0-only with a commercial option (see `COMMERCIAL.md`); data and documents are CC BY 4.0. Because of the dual licence, a code contribution can only be accepted if you agree in writing that the author may release it under both the AGPL-3.0 and the commercial licence.
