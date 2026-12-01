# src

`lid_eval.py`: the shared evaluation code. It reads FLORES-200 lines and the Appendix B table, applies the decision rules (raw argmax, the prior-corrected argmax of log p(l|x) minus 0.3 log n_l, half strength and permuted-prior placebos) and computes per-class F1, recall and FPR (percent), macro averages and the paired cluster bootstrap. It is sealed in results/freeze.json; changes go in a new AMENDMENT file, not in this file.
