# validate

Written apart from the producer code: neither script imports anything from src/ or scripts/.

- `validate_extension.py --out <new path>`: recomputes every metric from results/extension/predictions-devtest.npz, the paper's metric definition and PROTOCOL.md, and runs 11 planted corruptions that it must reject. The record for this package is results/extension-validation.json (24 of 24 checks passed, 11 of 11 corruptions rejected).
- `compare_rerun.py --started <time> --finished <time> --out <new path>`: compares results/rerun/ with results/extension/ field by field. The record is results/rerun.json (matched, 0 differences over 17 fields).

Both refuse to overwrite an existing output file.
