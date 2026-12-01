# Website: prior correction for OpenLID

A static Vite site. It shows the paper's FLORES-200 devtest result, our replay, the prior-correction test with one interval chart, and a line inspector over 6 saved devtest lines.

- `npm ci && npm run build` writes `dist/` with `index.html`, `404.html` and `data.json`. The build first runs `build/project_data.py`, which refuses to write `public/data.json` unless every `results/*-validation.json` passed and its input hashes still match, and reads the 6 sentences from the hash-checked FLORES-200 tarball in the shared cache.
- `npm run check` runs `build/check_projection.py`, which compares every field of `dist/data.json` back to claims.json, results/extension/metrics.json, the predictions file, Appendix B and FLORES-200.
- `python3 website/tools/check_export.py <record.json>` (from the package folder) checks a downloaded line record: data hash, claim ids, candidates, and that each decision is the argmax of the stored log-probabilities minus the stated share of 0.3 log n_l.
- QA: `cd ../../toolkit/qa && node qa.mjs <package folder>` reads `qa.config.json`.
- The base path comes from `SITE_BASE` in `vite.config.ts`. Numbers on the page come from claims.json; structural ones are listed in `claims-allow.txt`.
