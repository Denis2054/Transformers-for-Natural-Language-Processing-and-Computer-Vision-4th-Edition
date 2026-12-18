# Changelog

This changelog contains notable updates (past, present, and upcoming) to the **Transformers for Natural Language Processing and Computer Vision 4th Edition** repository.   
🐬 Indicates *new bonus notebooks* to explore. 

## December 18, 2026

### Changed
- **Frontier model: `gpt-4o-mini-2024-07-18` replaced by `gpt-6-luna`.** OpenAI shuts down `gpt-4o-mini-2024-07-18` on January 14, 2027 (notice of October 14, 2026) and lists `gpt-6-luna` as its replacement. One line changes in each registry below; the price fields and `last_verified` stamps are unchanged. OpenAI publishes no dated snapshot of `gpt-6-luna` yet, so the registries carry its only ID. The saved notebook outputs remain dated reference runs of `gpt-4o-mini-2024-07-18`.
  - `Chapter01/registry.json`: `frontier_model_id`, the frontier track.
  - `Chapter04/registry.json`: `second_platform_id`, the rung 2 second platform.
  - `Chapter12/registry.json`: `frontier_judge_model_id`, the optional frontier judge.
- **Chapter 14: `scikit-image` pin updated from `0.24.0` to `0.25.2`** in the GPU-backend install cell. `scikit-image 0.24.0` has no prebuilt package for Python 3.13. All other pins are unchanged, and the default reference backend installs nothing.
- **Chapter 16: `vllm` pin updated from `0.6.3` to `0.31.0`** in the optional heavy-backend install (`PREFLIGHT_GPU = True`). `vllm 0.6.3` requires `torch 2.4.0`, which has no build for Python 3.13; `vllm 0.31.0` accepts the book's `transformers==5.13.1`. The default simulator path is unchanged.
- **Chapter 15:** the cell that previews the page images now reads `messy_docs_v1_pages.npz` from the path `config.json` names instead of `/content/`, so it also runs on Kaggle and SageMaker Studio Lab.
- **Colab runtime settings:** Chapter 10 now opens on a T4 GPU, as the README states (it requested an A100). Chapters 11, 13 and 14 now open on a CPU runtime, which is all their default runs need.
- **`Chapter01/verify_chapter01.py`** now runs from the `Chapter01` folder (`python verify_chapter01.py`) and finds the scorer cell by its content rather than its position.

### Added
- **`LICENSE`:** the repository is released under the MIT License.

## December 8, 2026

### Changed
- **`sentencepiece` pin updated from `0.2.0` to `0.2.1`.** Google Colab now runs Python 3.13, and `sentencepiece 0.2.0` has no prebuilt package for that version. pip therefore tried to build it from source, the build failed, and none of the pinned packages in the install cell were installed (for example, the 4-bit model load then stopped on a missing `bitsandbytes`). `sentencepiece 0.2.1` provides prebuilt packages for Python 3.9 to 3.14, so the install cells work on current and earlier Colab runtimes. All other pins are unchanged.
  - Notebooks: Chapters 1, 2, 3 (`reasoning_roi.ipynb` and `reasoning_roi_rung_2b.ipynb`), 4, 5, 6, 9, 10, 12, 13, 15, 16, 17 and 18.
  - Chapter 8: `registry.json` (`rung23_pins`), which the notebook's install cell reads.
  - Chapters 7, 11 and 14 do not install `sentencepiece`.

### Added
- **Note on pip's `diffusers` message.** When an install cell pins `huggingface_hub`, pip may print a red `ERROR` saying that `diffusers` requires a newer `huggingface-hub`. This is a warning, not a failure: Colab preinstalls `diffusers`, these notebooks do not use it, and the pinned packages install correctly. A short note next to the install cell now explains this.
