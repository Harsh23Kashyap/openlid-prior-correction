# scripts

- `predict.py`: runs the released OpenLID model on one FLORES-200 split and stores the top 20 labels and log-probabilities per line, write-once.
- `run_baseline_dev.py <run name>`: control arm on the dev split plus the precision check; refuses to reuse a run folder.
- `run_extension.py`: the sealed devtest run (control, corrected, half strength, 5 placebos) into results/extension/.
- `rerun_extension.py`: the clean rerun into results/rerun/, in the same locked environment; not sealed, and it refuses to overwrite results/rerun/.

All four import `prt.integrity` from the research toolkit at `../../toolkit/`. The first three are sealed in results/freeze.json.
