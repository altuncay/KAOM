# KAOM Style 2/1

The May 2026 PDF is organized as 21 numbered lessons, in the same order as the source notes. The course is exposed as `KAOM_STYLE_21` with the group ID `kaom-style-21`; the home screen places it second, after “Temel Seviye Deklare”.

The PDF contains selectable text. `scripts/extract_kaom_style_21.py` uses Poppler `pdftotext -layout`, keeps each numbered section, joins wrapped prose lines, and groups consecutive bidding calls into one example card until the auction restarts at a lower bid. It converts the embedded Wingdings suit glyphs to Unicode suit symbols. In the course reader, suit symbols are colored and suit letters in bid notation are rendered as suit symbols. The source PDF is not copied into the repository.

To regenerate the course data, install/use Poppler and run:

```sh
python3 scripts/extract_kaom_style_21.py /path/to/KAOM_zel_anla_malar_may_s2026.pdf
node --test tests/navigation.test.cjs
```

The extractor checks the expected PDF SHA-256 before generating `content/kaom-style-21.js`.
