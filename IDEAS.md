# Ideas

## Candidates

1. Prior correction for a balanced test set (calibration pattern). Divide the OpenLID posterior by the training prior q_l, proportional to n_l^0.3 from the paper's own line counts, and compare macro F1 with the raw argmax on FLORES-200* devtest. Cost: one inference pass; no training.
2. Confusion-group abstention (abstention pattern). When the top two labels fall in a known confusion group (Arabic varieties, Chinese varieties), return the group label or abstain, and report precision against coverage. Cost: one inference pass; needs a rule for scoring group labels.
3. Test-side preprocessing ablation (assumption ablation). Apply the Moses non-printing-character removal used on the training data to the test lines and measure the change in macro F1. The paper does not say whether test text was cleaned. Cost: two inference passes; FLORES text is already clean, so the expected change is small.
4. Quantised model trade-off (efficiency pattern). Compare the released lid201-model.ftz with model.bin per class, not only by the README's macro F1 (0.921 against 0.927), with memory and lines per second on one CPU. Cost: one extra download.
5. Domain shift (documented shift pattern). Score the model on a second, non-Wikimedia test set to measure the single-domain limitation the paper states. Cost: a second labelled data set with a checked license; not available in this time box.

## Novelty check

Not searched (quick depth). The closest paper met in the reading is Costa-jussà et al. 2022 (NLLB), whose lid218e model shares the fastText architecture, hyperparameters and temperature sampling and is evaluated by raw argmax in its paper and in this one. Citing papers and the authors' later work were not checked, so candidate 1 may already exist; it is framed as a mechanism test of the paper's error analysis, with the raw argmax as control.

## Chosen hypothesis

Candidate 1. If the class prior learned under sampling with exponent 0.3 is a cause of the errors from low-count classes into high-count neighbours, then on the balanced FLORES-200* devtest the prior-corrected decision argmax over l of (log p(l|x) minus 0.3 log n_l) beats the raw argmax on macro F1 over 201 classes by at least 0.005, and the mechanism check moves the same way: recall of the 9 low-count confusion classes (8 Arabic dialects, yue_Hant) rises and false positives into arb_Arab and zho_Hant fall. If the errors come from features the model cannot separate, the two decisions tie within 0.005 and the confusion-group recalls barely move. A placebo that applies the same shifts to randomly permuted classes should not help; if it helps as much, the gain is not from the prior.
