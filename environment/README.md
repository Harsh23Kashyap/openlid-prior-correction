# Environment setup on a fresh machine

Tested on macOS arm64 (Darwin 25.6.0) with uv 0.11.31 on 2026-12-01. Needs about 1.3 GB of disk for the model and data, and about 1 GB of free RAM while predicting.

1. Python 3.11 (fasttext-wheel 0.9.2 has macOS arm64 wheels only up to CPython 3.11):

       brew install python@3.11        # or any CPython 3.11

2. Locked dependencies (fasttext-wheel 0.9.2, numpy 1.26.4, pytest 8.3.5; numpy stays below 2 because fastText 0.9.2's predict calls `np.array(..., copy=False)`, which NumPy 2 rejects):

       cd environment
       uv sync --frozen --python 3.11

3. Inputs, into the shared cache next to this projects folder (paths and hashes in inputs.json):

       mkdir -p ../../../cache/datasets/flores200 ../../../cache/models/laurievb-OpenLID-be5bd6c
       curl -sSL --fail -o ../../../cache/datasets/flores200/flores200_dataset.tar.gz https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz
       curl -sSL --fail -o ../../../cache/models/laurievb-OpenLID-be5bd6c/model.bin https://huggingface.co/laurievb/OpenLID/resolve/be5bd6c7f8d7c89e17d6bf1b37fff377c3f5430e/model.bin
       shasum -a 256 ../../../cache/datasets/flores200/flores200_dataset.tar.gz ../../../cache/models/laurievb-OpenLID-be5bd6c/model.bin
       tar -xzf ../../../cache/datasets/flores200/flores200_dataset.tar.gz -C ../../../cache/datasets/flores200

   Compare both hashes with inputs.json before running anything.

4. Tests: `environment/.venv/bin/python -m pytest -q tests` from the package root.

5. Runs go through the toolkit's heavy-job lock, for example:

       cd ../../toolkit && python3 -m prt heavy -- <package>/environment/.venv/bin/python <package>/scripts/run_baseline_dev.py <run name>
