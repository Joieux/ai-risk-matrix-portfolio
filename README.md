# AI Risk Assessment Matrix Generator

[![Verify matrix](https://github.com/Joieux/ai-risk-matrix-portfolio/actions/workflows/verify.yml/badge.svg)](https://github.com/Joieux/ai-risk-matrix-portfolio/actions/workflows/verify.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-155142.svg)](LICENSE)

Turn a CSV risk register into a 5×5, color-coded heatmap and a prioritized assessment in one command. The included example contains twelve fictional AI risk records. All inputs and outputs are local; this standalone tool never uploads the input.

![Example heatmap generated from 12 synthetic AI risks](examples/demo/risk_matrix.png)

![Workflow overview from CSV risk register to heatmap, prioritized CSV, and JSON outputs](docs/screenshots/workflow-preview.svg)

## Run locally

Requires Python 3.11 or newer. Tested on 3.13.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python risk_matrix.py examples/ai_risks.csv --out output
python -m unittest discover -s tests -v
```

The CSV needs the case-sensitive headers `risk_id,title,likelihood,impact,owner` in any order. Additional columns are ignored. Both ratings must be integers 1–5. Risk IDs are case-insensitively unique and at most 32 characters; titles and owners cannot be blank. Invalid input exits 2 with a diagnostic and does not create the output directory. A missing plot dependency exits 3.

| Rating | Likelihood anchor | Impact anchor |
|---|---|---|
| 1 | Rare | Negligible |
| 2 | Unlikely | Minor |
| 3 | Possible | Material |
| 4 | Likely | Major |
| 5 | Almost certain | Severe |

**Score = likelihood × impact.** Bands: 1–4 Low, 5–9 Moderate, 10–15 High, 16–25 Critical. Sorting is by score, then impact (both descending), then ID. The matrix includes counts and previews up to two IDs per populated cell; the JSON preserves every ID. Colors are accompanied by scores and band labels.

| Output | What it contains |
|---|---|
| `risk_matrix.png` | 1,650 × 1,275 heatmap; PNG renders without a graphical desktop. |
| `prioritized_risks.csv` | Original risk fields, score, band, and accountable owner in priority order. Formula-like text is escaped for spreadsheet use. |
| `risk_matrix.json` | Exact risk text, scoring rules, counts, average score, and complete cell membership for traceability. |

## Verify the scoring and ranking

The included 12-risk registry example produces an average score of 13.92, with 4 Critical, 6 High and 2 Moderate risks. Two risks share the 4×4 cell (score 16, Critical). Reducing one of those risks' likelihood from 4 to 2 changes its score from 16 to 8 (Moderate) and updates the priority ordering. Scores, severity labels and complete cell membership are available in the JSON output. The test suite checks scoring, input validation, deterministic ranking and output generation.

## Scope and limitations

The sample data is synthetic. This is a triage visualization, not a probability model, formal certification, or risk acceptance decision. In a real program, define the ratings and assessment horizon with stakeholders, record rationale and evidence, distinguish inherent from residual risk, and follow your organization's approval and review process.
