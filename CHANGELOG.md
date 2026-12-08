# Changelog

This changelog contains notable updates (past, present, and upcoming) to the **Transformers for Natural Language Processing and Computer Vision 4th Edition** repository.   
🐬 Indicates *new bonus notebooks* to explore. 

## December 8, 2026

### Changed
- **`sentencepiece` pin updated from `0.2.0` to `0.2.1`.** Google Colab now runs Python 3.13, and `sentencepiece 0.2.0` has no prebuilt package for that version. pip therefore tried to build it from source, the build failed, and none of the pinned packages in the install cell were installed (for example, the 4-bit model load then stopped on a missing `bitsandbytes`). `sentencepiece 0.2.1` provides prebuilt packages for Python 3.9 to 3.14, so the install cells work on current and earlier Colab runtimes. All other pins are unchanged.
  - Notebooks: Chapters 1, 2, 3 (`reasoning_roi.ipynb` and `reasoning_roi_rung_2b.ipynb`), 4, 5, 6, 9, 10, 12, 13, 15, 16, 17 and 18.
  - Chapter 8: `registry.json` (`rung23_pins`), which the notebook's install cell reads.
  - Chapters 7, 11 and 14 do not install `sentencepiece`.

### Added
- **Note on pip's `diffusers` message.** When an install cell pins `huggingface_hub`, pip may print a red `ERROR` saying that `diffusers` requires a newer `huggingface-hub`. This is a warning, not a failure: Colab preinstalls `diffusers`, these notebooks do not use it, and the pinned packages install correctly. A short note next to the install cell now says so, in every notebook that installs packages.
