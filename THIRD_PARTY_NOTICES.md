# Third-party notices

## Unslop

- Author: Damir Sokolovsky (https://heydamir.design/unslop)
- License: CC BY 4.0
- Version: commit 620163e
- Use: its signs list and passes were the checklist for the website design review (website/UNSLOP_REVIEW.md) and informed website/UI-SPEC.md. No text or code from it is copied into the site.

## FLORES-200 devtest sentences

- Source: https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz, sha256 b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6
- License: CC BY-SA 4.0
- Use: 6 devtest sentences are quoted unchanged on the site and in website/public/data.json (yue_Hant lines 511 and 1, acm_Arab line 916, arb_Arab line 2, ast_Latn line 239, afr_Latn line 855). Those quoted sentences stay under CC BY-SA 4.0.

## Website build tools

- vite 7.3.8, MIT, and typescript 5.9.3, Apache-2.0, as read from their package.json files in website/node_modules. They are dev dependencies; the built files in website/dist may include Vite's small module-loading helper, which is under Vite's MIT license.

## OpenLID model and paper data

- Model: OpenLID, https://huggingface.co/laurievb/OpenLID revision be5bd6c7f8d7c89e17d6bf1b37fff377c3f5430e, gpl-3.0 per its model card. Not redistributed here; environment/inputs.json records where to download it and its sha256. results/ holds this study's model outputs (top 20 labels and log-probabilities per devtest line).
- Paper data: data/paper_appendix_b.tsv copies the Appendix B table of An Open Dataset and Model for Language Identification (Burchell, Birch, Bogoychev and Heafield, ACL 2023, DOI 10.18653/v1/2023.acl-short.75) from the arXiv 2305.13820v1 LaTeX source. The paper's license was not checked.

## Python dependencies

- fasttext-wheel 0.9.2 (MIT), numpy 1.26.4 (BSD), pytest 8.3.5 (MIT), as given in each package's METADATA. Pinned in environment/uv.lock and installed by `uv sync --frozen`; none is copied into this folder.
