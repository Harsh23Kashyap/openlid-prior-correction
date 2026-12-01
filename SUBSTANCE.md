# Substance

## What an expert learns

Dividing OpenLID's posterior by its p_l^0.3 training prior lifts macro F1 on FLORES-200 devtest by only 0.00264 (interval [0.00230, 0.00299] over 1012 sentence ids), inside the 0.005 tie margin, and yue_Hant recall stays at 6 of 1012 lines, so the stated training prior does not explain the yue_Hant and Arabic dialect confusions.

## Strongest objection

The test only rules out the prior as stated in the paper, n_l^0.3 from the Appendix B counts at full strength. The fitted model may have learned a class bias that differs from that formula, so a correction estimated from held-out data (for example, fitted per-class offsets) could still find a prior effect that this fixed correction misses. The FLORES-200 devtest is also one domain with a uniform class mix, so the result says nothing about skewed real-world traffic.

## Auditor verdict

Accept (2026-12-01, quick depth). The package answers one sealed question with a clean outcome: the control replays Table 1 (macro F1 0.9273 against 0.927 over 201 classes), and the prior correction is a tie with the target missed (+0.00264, interval [0.00230, 0.00299] over 1012 sentence ids). The result was validated separately (24 of 24 checks, 11 of 11 planted corruptions rejected) and rerun with 0 differences over 17 fields. All 15 claims trace to stored results. Not thin: the negative result is specific and the strongest objection above names the next test. It is a test of the paper's stated prior, not a new method, and every file reports it that way.
