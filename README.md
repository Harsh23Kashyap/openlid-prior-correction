# OpenLID and its training prior: a replay and a test on FLORES-200 devtest

An independent study of the paper An Open Dataset and Model for Language Identification (Burchell, Birch, Bogoychev and Heafield, ACL 2023, DOI 10.18653/v1/2023.acl-short.75). It replays the paper's headline result with the released OpenLID model, then tests one change to the model's decision rule.

- [Live study and interactive explorer](https://harsh23kashyap.github.io/openlid-prior-correction/)
- [GitHub repository](https://github.com/Harsh23Kashyap/openlid-prior-correction)

## The question

OpenLID was trained on lines sampled in proportion to p_l^0.3. Its worst errors run from low-count classes into high-count neighbours: yue_Hant read as zho_Hant, and 8 Arabic dialects read as arb_Arab. On FLORES-200 devtest, does dividing the model's posterior by that training prior change macro F1, and do the changes land in those confusion groups?

## The finding

- Control (the paper's own rule, the raw argmax of the posterior): macro F1 0.9273 over 201 classes and 203,412 devtest lines, against 0.927 in the paper's Table 1; macro FPR 0.0332 against 0.033 (percent).
- Prior-corrected decision: macro F1 0.9299. Delta +0.00264, 95% paired cluster bootstrap interval [0.00230, 0.00299] over 1012 sentence ids (2000 resamples, seed 20261201).
- Outcome by the rule sealed before the run: a tie. The interval excludes zero but lies inside the tie margin of plus or minus 0.005, and the target (delta at least 0.005 with the interval above zero) was missed.
- The named confusions mostly stayed. yue_Hant recall went from 3 to 6 of 1012 lines. Of the summed per-class F1 change (0.531 over 201 classes), 0.515 came from the 190 classes outside the named groups. arb_Arab recall fell from 599 to 467 of 1012 lines.
- Placebo control: the same shifts on 5 random permutations of the classes gave delta from -0.00272 to -0.00006; none of 5 was positive.

FINDINGS.md has the full result and CLAIMS.md lists every number with its evidence.

## What was reproduced, extended and built

- Reproduced (actual local execution): Table 1's 201-language row for OpenLID on FLORES-200 devtest, and the per-class F1 values of Appendix B (mean absolute difference 0.00007 over 201 classes). BASELINE_FIDELITY.md has the tolerances, written before the run.
- Extended and measured (actual local execution): the prior-corrected decision, a half-strength version (delta +0.00149, interval [0.00125, 0.00174]) and 5 placebos, under the protocol in PROTOCOL.md, sealed in results/freeze.json before any devtest line was predicted.
- Checked: a separately implemented validator (validate/) passed 24 of 24 checks and rejected 11 of 11 planted corruptions; a clean rerun matched with 0 differences over 17 fields, on one laptop.
- Application (website/): a static page with the paper's result, the replay, one interval chart and a line inspector over 6 saved devtest lines. You pick a line, step the correction from none to half to full strength, compare the two rankings and export a record that website/tools/check_export.py can check.

## How to run it

Commands run from this folder unless a step says otherwise. Setup on a fresh machine is in environment/README.md: CPython 3.11, `uv sync --frozen --python 3.11` in environment/, and the model and FLORES-200 downloads with their sha256 values from environment/inputs.json. The code expects the model and data under `../../cache/` and the research toolkit (`prt`) at `../../toolkit/`; this release does not include the toolkit, and scripts/ and tests/ import its `integrity` module.

- Tests: `environment/.venv/bin/python -m pytest -q tests`
- Baseline on the dev split: `environment/.venv/bin/python scripts/run_baseline_dev.py <run name>`
- Extension: `environment/.venv/bin/python scripts/run_extension.py` (writes results/extension/ once and refuses to overwrite it)
- Validator: `environment/.venv/bin/python -B validate/validate_extension.py --out <new path>`
- Clean rerun: `environment/.venv/bin/python -B scripts/rerun_extension.py`, then `environment/.venv/bin/python -B validate/compare_rerun.py --started <time> --finished <time> --out <new path>` (both refuse to overwrite earlier results)
- Site: `cd website && npm ci && npm run build && npm run check`, then `npm run preview` (binds 127.0.0.1)

## Evidence labels

Each claim in CLAIMS.md carries one label: `actual local execution` (run on this laptop), `separately implemented local validation` (recomputed by code that imports nothing from src/ or scripts/), `clean rerun` (rerun in the same locked environment), `authored diagnostic` (computed after the run from saved outputs) or `unrun`.

## Limits

- One test domain. FLORES-200 devtest has the same 1012 lines in every class, the uniform test prior the correction assumes. On a test set with a skewed class mix this correction is the wrong one, and it was not tried there.
- Only the prior as the paper states it (n_l^0.3, counts from Appendix B, exponent from Section 3.3) was tested. A class bias fitted on held-out data could still find an effect that this fixed correction misses.
- The protocol was frozen on one laptop before the run; that is a local freeze, not a public pre-registration. The rerun matched on that laptop only.
- Unrun: the NLLB lid218e and CLD3 rows, the quantised model, a second test domain and a rerun on a different CPU.

## Licenses and credits

- Code in this folder: MIT (LICENSE).
- Paper, model and data: the paper by Laurie Burchell, Alexandra Birch, Nikolay Bogoychev and Kenneth Heafield; the OpenLID model (GPL-3.0 per its model card), not included here; FLORES-200 (CC BY-SA 4.0), of which 6 devtest sentences are quoted on the site. DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md have the details.

Built by Harsh Kashyap.

An independent study of An Open Dataset and Model for Language Identification (Burchell, Birch, Bogoychev and Heafield); not affiliated with or endorsed by its authors.
