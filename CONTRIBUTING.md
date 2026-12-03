# Contributing

Thank you for your interest in The Monoculture Alarm.

- **The study is preregistered** (https://doi.org/10.17605/OSF.IO/WVUC7). Files listed in `prereg/FREEZE.json` are frozen. A change to any of them is a deviation and is logged in `prereg/OSF_preregistration.md` (section 7) with the date, reason and new hash.
- **Bugs and questions:** please open an issue using the templates.
- **Pull requests:** run `make test` and `python scripts/audit_prereg.py` before opening one. The CI runs both and checks that no frozen file changed.
- **Reproducing results:** see "Run the real study" in the README. Every run writes its config, code hash and logs to `runs/`.

Code is MIT licensed; data and documents are CC BY 4.0.
