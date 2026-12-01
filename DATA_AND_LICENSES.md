# Data and licenses

| Item | Source | Version and hash | License | In this package |
|---|---|---|---|---|
| Our code (src/, scripts/, tests/, validate/, website/ source) | written for this study | this folder | MIT (LICENSE) | yes |
| OpenLID model, model.bin | https://huggingface.co/laurievb/OpenLID | revision be5bd6c7f8d7c89e17d6bf1b37fff377c3f5430e, 1,233,956,788 bytes, sha256 0e2bc6d0d3048b38c4e2e8aa77b4618108670eb91cb72544d3340f605964a78b | gpl-3.0 (model card) | no; downloaded to the shared cache, recorded in environment/inputs.json |
| OpenLID code repository | https://github.com/laurieburchell/open-lid-dataset | commit 797e89685fa1950451849eb693a04cba16449804 | GPL-3.0 (LICENSE file read) | no; its README was read for the model and predict commands, no file from it is copied |
| FLORES-200 | https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz | 25,585,843 bytes, sha256 b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6 | CC BY-SA 4.0 | 6 devtest sentences, quoted unchanged in website/public/data.json, website/dist/data.json and on the page; they stay under CC BY-SA 4.0 |
| Appendix B table of the paper | arXiv 2305.13820v1 LaTeX source; same numbers as the ACL Anthology PDF, DOI 10.18653/v1/2023.acl-short.75 | 201 rows, data/paper_appendix_b.tsv | the paper's license was not checked | yes, as data/paper_appendix_b.tsv (codes, language names, training line counts, per-class F1 and FPR for OpenLID and NLLB), with the source cited |
| Paper PDF and LaTeX | ACL Anthology and arXiv | as in SOURCES.md | not checked | private/ only, never public |
| Model outputs | our runs of the model above | results/extension/predictions-devtest.npz and results/rerun/predictions-devtest.npz (sha256 97880e8953eeaedabda76057e9e68df11f9e671f883e9698dfdce890aae243ad), top 20 labels and log-probabilities per devtest line | not checked whether the model's GPL-3.0 terms reach its outputs | yes, in results/ |
| fasttext-wheel 0.9.2, numpy 1.26.4, pytest 8.3.5 | PyPI, pinned in environment/uv.lock | as locked | MIT, BSD (numpy), MIT, from each package's METADATA | no; installed by `uv sync --frozen` |
| vite 7.3.8, typescript 5.9.3 | npm, pinned in website/package-lock.json | as locked | MIT, Apache-2.0 | no; installed by `npm ci`; website/dist may contain Vite's module-loading helper (MIT) |

Not checked: the NLLB lid218e license (that model was not used), the license of the paper text, and whether GPL-3.0 applies to model outputs. This table is a record of what was read, not legal advice.
