# Translation Strategies for Forms of Address in English–Chinese Subtitles

英漢字幕中稱呼語的翻譯策略：基於平行語料庫的研究

Open **index.html** in a current browser. The static site includes an English and Traditional Chinese explorer, three linked graphics, Codebook, Learning Report, AI declaration and source notes. Every filter, search and chart drill-down uses query parameters.

## Full subtitle text

The online explorer requests two ranges of the official OPUS archive (8.5 MB total) without sending browser credentials. It checks both range hashes and all 550 pair hashes, then displays and searches the exact subtitle lines in the browser. The public files contain derived records, address forms and release-specific row locators. Keep downloaded ranges and reconstructed files outside the Pages repository. The commands below reconstruct them for offline review.

```sh
python research/acquire.py ../private-opus
python research/pipeline.py ../private-opus
python research/verify.py ../private-opus
```

Requires Python 3.14 and curl. The input ranges total 8.5 MB. The script verifies the range hashes, then creates `private-subtitle-pairs.json` and `private-human-review.csv` inside the private folder. In the explorer expand **Load full subtitle pairs locally** and select the JSON. The browser validates every pair hash and keeps full text in memory for searching and display. The site's CSV export contains derived fields.

## Student checks

Open the private review CSV after generation. It includes the fixed 50-pair sample, original sides, archive link, row ID, provisional strategy and space for corrections. To reproduce a row, match the same one-based line in both named members of the pinned archive. The public review index has the same IDs with blank text columns. Mark a row yes only after you personally verify both lines, their alignment, vocative interpretation and coding. Document corrections, restate Codebook definitions, and add personal reflection. The pipeline generates the initial review baseline. The current counts are recorded in the production manifest.

With the completed private CSV, run `python research/apply_student_review.py PATH_TO_CSV` for a dry run. Add `--write` to apply. Use verdict `confirm` or `correct_category` with `yes` and a short evidence note. Use verdict `reject` or `unresolved` with `no` and a note for records requiring adjudication and replacement. Category codes are `direct`, `substitute`, `general` and `omit`. The importer retains sentence hashes and publishes no private notes. After corrections, regenerate the slide statistics if needed and keep a copy of the reviewed sheet. Running the corpus build again recreates the baseline. To verify the reviewed release from scratch, run `python research/verify.py ../private-opus --student-review PATH_TO_CSV` with the private worksheet.

## GitHub Pages

Extract the public package and upload the contents of its `address-corpus` folder to the repository root. Set **Settings → Pages → Deploy from a branch → main → / (root)**. Submit both the Pages and repository URLs. The browser application scripts are obfuscated in the public package. Data, the report and reproduction instructions are available for academic review.

## Sources

[OPUS OpenSubtitles v2024](https://opus.nlpl.eu/legacy/OpenSubtitles-v2024.php) · [OpenSubtitles.org](https://www.opensubtitles.org/) · [OpenSubtitles2016 methodology paper](https://aclanthology.org/L16-1147/)

See [research notes](research/method.md) for the frame, counts, pilot, limits and theory. The 2024 Moses format provides pair ordering, and the website identifies its IDs as archive rows. Source direction is unknown throughout.
