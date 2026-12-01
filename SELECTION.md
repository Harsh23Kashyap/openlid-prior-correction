# Paper selection: Alexandra Birch (Edinburgh)


## Candidate 1: An Open Dataset and Model for Language Identification

- Venue and year: ACL 2023, short paper. DOI 10.18653/v1/2023.acl-short.75; arXiv 2305.13820v1.
- Authors: Laurie Burchell, Alexandra Birch, Nikolay Bogoychev, Kenneth Heafield. Birch is author 2 of 4. The author block (ACL PDF page 1 and the arXiv v1 LaTeX source) lists all four at ILCC, School of Informatics, University of Edinburgh, with Birch's university email address. Birch's Students page lists Laurie Burchell under "Graduated".
- Open access: https://aclanthology.org/2023.acl-short.75.pdf (14 pages) and https://arxiv.org/abs/2305.13820v1.
- Code: https://github.com/laurieburchell/open-lid-dataset at commit 797e89685fa1950451849eb693a04cba16449804. LICENSE read in full: GNU General Public License v3 (674 lines). The README says the model is under GPL-3.0. The README documents only download, `fasttext predict` and training commands. The full file tree was not listed (the shallow clone was denied in this session and the GitHub API was avoided), so whether the repo has an evaluation script is still an open question.
- Model: Hugging Face laurievb/OpenLID at revision be5bd6c7f8d7c89e17d6bf1b37fff377c3f5430e, file model.bin, 1,233,956,788 bytes (goes to the shared cache), model card license gpl-3.0. A quantised lid201-model.ftz is also released; the README gives macro F1 0.921 for it against 0.927 for the full model.
- Test data: FLORES-200 from https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz (25,585,843 bytes). License CC-BY-SA 4.0: read in the "Licenses" section of the facebookresearch/flores README and in its LICENSE_CC-BY-SA file. The 21 GB training set (mixed research licenses listed in licenses.md, some with "No explicit license") is not needed, because only the released model is evaluated.
- Comparison model (Table 1 NLLB row): lid218e.bin from https://dl.fbaipublicfiles.com/nllb/lid/lid218e.bin (1,176,355,829 bytes). Its license was not checked in this stage.

### Feasibility gate

- Authorship: pass. Author 2 of 4, Edinburgh affiliation printed in the paper.
- Access: pass. Open PDF and arXiv source bundle, both downloaded.
- Artifact: pass. Released model under GPL-3.0; repo LICENSE read.
- Data: pass. FLORES-200 is public, CC-BY-SA 4.0, 25.6 MB.
- Compute fit: pass, estimated, unrun. The experiment is inference only: 201 languages times 1012 devtest sentences gives 203,412 lines. The model needs about 1.2 GB of disk and RAM. Install from pip wheels with no compiler: `fasttext-wheel` 0.9.2 (MIT) has macOS arm64 wheels for CPython 3.8 to 3.11. The laptop default is Python 3.14.6, so the environment needs a uv-managed Python 3.11. `fasttext` 0.9.3 has a macOS arm64 wheel only for cp39. The paper's timing (22.4 s for 206,448 lines on a 76-CPU node) is a wall-clock figure and is not a reproduction target.
- Scale: pass. The full test set fits, so no scaling down is needed and the effect is measured at the paper's own scale.

### Substance scores (my judgement)

- Scientific value 21/30: open, audited training data for a 201-language LID model, with per-language results published. The main claim rests on one table.
- Centrality 21/25: the topic is her stated main area, multilingual NLP. She is second author, not first or last.
- Headroom 16/20: the paper names weaknesses that can be measured here: Arabic dialects (F1 from 0.0020 to 0.4894), Yue Chinese (F1 0.006) and a single-domain test set. Also, the per-language appendix table does not reproduce the 193-language column of Table 1 (see private/notes/reading-notes.md).
- Scale invariance 15/15: the full-scale evaluation runs on this laptop.
- Application and fit 8/10: LID is the first filter in MT data pipelines, and the test needs only a CPU.
- Total: 81/100.

## Not gated

The speed rule stops at the first pass, so no second candidate was gated. The three initial candidate list titles listed in PROFILE.md are still unchecked.

## Chosen paper

Chosen paper: An Open Dataset and Model for Language Identification (Burchell, Birch, Bogoychev, Heafield; ACL 2023).

Primary experiment: Table 1, the macro-average F1 and false positive rate of the released OpenLID model on FLORES-200* devtest (201 languages, paper: F1 0.927, FPR 0.033). Second step: the 193-language comparison against NLLB lid218e (paper: 0.959 and 0.020 against 0.950 and 0.023). It won because it was the only candidate gated and it passed every check: pip wheels, public data, and an inference-only experiment that should finish well under 30 minutes (an estimate; not run yet).
