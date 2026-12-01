# Gap: An Open Dataset and Model for Language Identification (Burchell, Birch, Bogoychev, Heafield; ACL 2023)

## Demonstrated

- A fastText classifier trained on 121 million audited lines in 201 language classes gets macro F1 0.927 and macro FPR 0.033 (percent) on FLORES-200* devtest (201 languages times 1012 sentences), and beats NLLB lid218e on the 193 languages both cover (F1 0.959 against 0.950, FPR 0.020 against 0.023; Table 1).
- Assumptions: one test domain (Wikimedia text translated for FLORES), a balanced test set (1012 lines per class), top-1 decisions, the NLLB hyperparameters unchanged, and training data drawn with probability proportional to p_l^0.3 (Section 3.3), so the class prior the model learned is far from the uniform test prior.
- The paper credits the gain to the data and the audit, since the architecture matches NLLB. The weak cases it names: 8 Arabic dialects (F1 0.0020 to 0.4894) and Yue Chinese (F1 0.0059, with 1004 of 1012 yue_Hant lines labelled zho_Hant in Figure 1).

## Reproducible here

- Inference only, at the paper's full scale: the released model (1,233,956,788 bytes, sha256 checked against the Hugging Face LFS hash) and the public FLORES-200 test data run on this laptop's CPU.
- Not reproduced: training (the 21 GB training set and a 76-CPU node), the NLLB and CLD3 rows (lid218e license unchecked, about 1.18 GB more disk), and the timing figure.

## Weakness

- The errors in the two named confusion groups all run from a class with few training lines into a neighbour with many: yue_Hant (63,254 lines) into zho_Hant (2,018,541), and the 8 dialects (1,598 to 67,952 lines) into Modern Standard Arabic (7,000,000). Under sampling with exponent 0.3 the learned prior still favours the larger neighbour by a factor of e^1.04 (about 2.8) for zho_Hant over yue_Hant and e^1.39 to e^2.52 (about 4 to 12) for arb_Arab over a dialect (computed from the Appendix B line counts).
- FLORES-200* is balanced, so the Bayes decision for this test set divides the posterior by the training prior. The paper evaluates the raw argmax and does not test whether the prior, rather than the features, causes these errors.
- Fidelity questions recorded in stage 3: the 193-language column of Table 1 does not equal the mean of the Appendix B rows (0.9568 and 0.0234 against 0.959 and 0.020), and the Appendix B line counts sum to 118,011,791 (mean 590,059 per language) while Section 3.4 gives a mean of 602,812 before sampling.

## Prior work

- Not searched at quick depth. The closest work met in the reading is the NLLB LID model (Costa-jussà et al. 2022), which uses the same fastText setup and the same temperature sampling (from Arivazhagan et al. 2019) and also reports raw argmax results. Whether NLLB, the OpenLID authors' later work or the LID literature already applies a test-time prior correction to this model is unknown here.
- The correction itself is the standard prior-shift adjustment of a probabilistic classifier's outputs; it is framed here as a test of the error mechanism, not as a new method.

## Outcomes

- Useful: the prior-corrected decision raises macro F1 on 201 classes by at least 0.005 with a 95% cluster-bootstrap interval above zero, and the gain sits in the confusion groups (their recall rises, false positives into arb_Arab and zho_Hant fall). That would say the class prior, not only the data, limits the reported weak cases, at zero training cost.
- Tie: the interval lies inside plus or minus 0.005. The confusions then come from features the model cannot separate, which supports the paper's reading that better data is the lever.
- Failure: macro F1 falls by more than 0.005, meaning the softmax outputs are too miscalibrated for a prior correction, or the counts in Appendix B do not describe the effective training prior.
- Inconclusive: fewer than 50 discordant lines, or an interval half-width above 0.0025.
