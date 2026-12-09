# people_sim

Prototypes for the Reaction Engine idea (`reaction_engine.md`): text against a
simulated population, powered by a local System 1 decision model.

## Prototype 1 — 10-member panel (`reaction_panel_prototype.ipynb`)

A Jupyter notebook that polls a locally generated 10-member panel for a
German LinkedIn-using developer cohort on any text, using
[Strands Decider 2B](https://huggingface.co/StrandsAgents/strands-decider-2B-hobson-v21)
locally on Apple Silicon. One forward pass per member; the reaction model does
not generate text.

The panel is an exploratory, reproducible sample from the Stack Overflow
Developer Survey 2026 of respondents reporting residence in Germany, a
developer role, positive professional experience, and LinkedIn use for
technology-related purposes in the past year. It is not a representative
LinkedIn audience or a prediction of actual behavior or feed exposure.
Each re-poll samples one categorical reaction per member from that member's
model probabilities; the model's argmax choice and probabilities remain visible
for context. These distributions are not calibrated human-reaction estimates.

Outputs:

- expected reaction share from per-member probabilities plus one independently
  sampled reaction per member
- per-member probability heatmap
- A/B delta map between two wordings of the same announcement
- optional live re-poll widget (edit text, press button)

### Run

```bash
uv sync
uv run python population_builder.py --render-archetypes --write-panel
uv run jupyter lab reaction_panel_prototype.ipynb
```

Before building the panel, download the official 2026 CSV and schema and verify
their pinned SHA-256 values using the commands in `data/README.md`. The raw
survey files and generated row-level panel stay local and are git-ignored.
`--render-archetypes` uses the pinned local Ollama model; see `data/README.md`
for setup. The builder emits only aggregate counts and writes the panel to
`data/generated/panel_2026.json`.

First execution downloads the model weights (~4 GB) from Hugging Face; the
engine then loads on `mps` in a few seconds. Measured on an M4 Max (sequential
calls, reference conv kernel): ~220-245 ms per member battery, re-polls not
faster (no cross-call state cache) — a 1,000-member sequential poll is ~3.7 min.
The timing section in the notebook has the full breakdown.

### Files

- `reaction_engine.md` — the product idea
- `reaction_panel_prototype.py` — notebook source (jupytext percent format);
  edit this and regenerate the notebook with
  `uvx jupytext reaction_panel_prototype.py --to ipynb`
- `population_builder.py` — validates the pinned source, reports aggregate
  cohort counts, and generates the local-only panel
- `data/README.md` — 2026 and 2022 source provenance, filters, licensing, and
  privacy handling

## Tests

Run the data-free unit suite with:

```bash
uv run pytest -q
```

Tests use synthetic records and do not require the survey files or local models.

## Code quality hooks

Install the repository's pre-commit hooks once per checkout, then run them
manually across all tracked files with:

```bash
uv sync
uv run pre-commit install
uv run pre-commit run --all-files
```

The hooks run Ruff lint/formatting, file-hygiene checks, and the pytest suite
before commits. GitHub Actions runs the same data-free checks on pull requests
and pushes to `main`; CI installs only the test/quality dependency group and
does not download survey data or model weights.

## Project records

- `AGENTS.md` — repository conventions and instructions for keeping project
  records current
- `STATUS.md` — current implementation state and next milestone
- `DECISIONS.md` — rationale for product, data, and methodology decisions
- `data/README.md` — survey dataset provenance, license, and handling notes
