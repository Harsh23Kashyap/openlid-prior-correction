# Feasibility: OpenLID prior-correction study

Checked 2026-12-01 on this laptop (macOS arm64, Darwin 25.6.0, 32 GB free disk before downloads).

## Tool versions

- uv 0.11.31 (Homebrew), CPython 3.11.15 from Homebrew python@3.11.
- Locked in environment/uv.lock (10 packages resolved): fasttext-wheel 0.9.2 (MIT), numpy 1.26.4, pytest 8.3.5, with pybind11 3.1.0, setuptools 84.2.1, iniconfig 2.3.1, packaging 26.4 and pluggy 1.7.0 pulled in.
- numpy is held at 1.26.4 because fastText 0.9.2's predict calls `np.array(..., copy=False)`, which NumPy 2 rejects.

## Install commands used

    cd environment
    UV_CACHE_DIR=<root>/cache/uv uv lock --python 3.11
    UV_CACHE_DIR=<root>/cache/uv uv sync --frozen --python 3.11

All installs were wheels; nothing was compiled and no install script ran.

## Pinned inputs

| Input | Source | Bytes | sha256 | Checked |
|---|---|---|---|---|
| OpenLID model.bin | huggingface.co/laurievb/OpenLID, revision be5bd6c7f8d7c89e17d6bf1b37fff377c3f5430e | 1,233,956,788 | 0e2bc6d0d3048b38c4e2e8aa77b4618108670eb91cb72544d3340f605964a78b | equals the LFS hash recorded in SOURCES.md |
| FLORES-200 | dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz | 25,585,843 | b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6 | size equals the stage 3 header value |
| Appendix B table | arXiv 2305.13820v1 LaTeX, copied to data/paper_appendix_b.tsv | 201 rows | fc5159ecb3f745a6a7e8ba2a288a722867e0f335d532662daee399265d3a94a3 | codes equal the 201 model labels |

Both large files live in the shared cache (cache/models/laurievb-OpenLID-be5bd6c/ and cache/datasets/flores200/), not in the package. environment/inputs.json holds the same values for the runners.

## Preflight results

- Model file header: fastText magic number 793712314, format version 12. It is fastText's own binary format, read by its C++ loader; it is not a pickle, and it is not safetensors or GGUF either. No other format of this model is released, so this is a recorded exception to the safetensors-or-GGUF rule.
- Label sets: the model has 201 labels; FLORES-200 has 204 languages per split; the 3 without a model label are aka_Latn, arb_Latn and min_Arab, as the paper says (Section 3.1.1).
- Line counts: 997 per language in dev and 1012 in devtest, checked by the loader on every read (dev read; devtest only listed).
- Prediction cost: 200,397 dev lines with the full 201-class posterior in 39.9 s on one CPU core (receipt in results/dev/baseline-run2).
- Tests: 11 of 11 pass (`environment/.venv/bin/python -m pytest -q tests`).
- Isolation: runs use a cleared environment (PATH, LC_ALL and PYTHONHASHSEED only), so no credentials reach the model process. No network access is needed after the downloads.
- Not checked: the NLLB lid218e license and the quantised lid201-model.ftz, since neither is used.
