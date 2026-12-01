# Exposure ledger

What any agent saw before the seal. Devtest is the evaluation cohort; dev is the development slice.

| Date | Who | Data | What was seen | Effect on design |
|---|---|---|---|---|
| 2026-12-01 | stages 1 to 3 | Paper Appendix B, Table 1, Figure 1 | Published per-language devtest F1 and FPR for OpenLID (control arm) and NLLB | Public before this study; chose the confusion groups (8 Arabic dialects, yue_Hant) named in the hypothesis |
| 2026-12-01 | stages 4 to 8 | FLORES-200 tarball | File list only (204 languages per split, dev and devtest); no devtest sentence text read, no devtest prediction made | None |
| 2026-12-01 | stages 4 to 8 | FLORES-200 dev split | Control-arm predictions and per-class metrics (results/dev/) | Used for the fidelity check and the cohort-size calculation; no corrected-arm decision computed on dev |
