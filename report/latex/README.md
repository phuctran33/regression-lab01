# HCMUS LaTeX Project Report

## Build the PDF

Use TeX Live or MacTeX with pdfLaTeX, BibTeX, `latexmk`, and
VnTeX for the Vietnamese names. Run this command from the repository
root with Python 3.

```bash
python3 -m report.build
```

The command builds [integration.pdf](../integration.pdf) and removes
temporary files. [main.tex](main.tex) reads `content/`,
`ref/references.bib`, and the saved figures in
[figures/final](../figures/final/). The standard build uses the
figures and results already in the repository.

## Reproduce Results and Figures

Install the versions in `requirements.txt` in a Python 3.11 or
3.12 environment. Run the following commands from the repository
root. [Dependencies](../../requirements.txt)

```bash
mkdir -p output/report-rebuild
python -m source.analysis.comparison --output output/report-rebuild/comparison.json
python -m source.analysis.m2_week2 --output-dir output/report-rebuild/m2
python -m report.build --refresh \
  --comparison output/report-rebuild/comparison.json \
  --m2-directory output/report-rebuild/m2
```

`--refresh` regenerates the English vector figures and updates the
evidence tables in [integration.md](../integration.md). The LaTeX
tables in `content/` record the verified results at `bf95216`. If the
data or training procedure changes, check the tables, interpretation,
and SHA-256 recorded in `main.tex` before releasing a new PDF.

Section 7 describes the four application tabs, both prediction modes,
the worked examples, deployment, and Python–JavaScript checks. Its
four screenshots show the Vietnamese interface as it appears in the
live application. [Live web application](https://palmer-penguins-lab01.vercel.app/) ·
[Image and font credits](../figures/wildlife/credits.md)

## HCMUS Template

Hoang-Quan Tran wrote the HCMUS report template. The included style
and logo are byte-identical to his source. [Overleaf template](https://www.overleaf.com/latex/templates/hcmus-report-template/zyrhmsxynwqs) ·
[Source at 7120b20](https://github.com/khongsomeo/hcmus-unofficial-report-template/tree/7120b2050cb1da31bea2818b306cca5432e1cb76/report) · [GPL-3.0](LICENSE)

The report keeps the template's Letter page size, margins, 12 pt
body text, cover rules, headers, and footers. The English edition
uses 1.33 body line spacing, more compact heading spacing, and a
shared page for the contents, tables, and figures. PDF bookmarks
include subsection headings.
