# people_sim

Prototypes for the Reaction Engine idea (`reaction_engine.md`): text against a
simulated population, powered by a local System 1 decision model.

## Prototype 1 — 10-member panel (`reaction_panel_prototype.ipynb`)

A Jupyter notebook that polls a hand-written 10-person panel (German developer
audience, grounding grade D) on any text, using
[Strands Decider 2B](https://huggingface.co/StrandsAgents/strands-decider-2B-hobson-v21)
locally on Apple Silicon. One forward pass per member; no text generation.

Outputs:

- reaction distribution (choice: gut reaction, with full probabilities)
- per-member probability heatmap
- A/B delta map between two wordings of the same announcement
- optional live re-poll widget (edit text, press button)

### Run

```bash
uv sync
uv run jupyter lab reaction_panel_prototype.ipynb
```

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

## Project records

- `AGENTS.md` — repository conventions and instructions for keeping project
  records current
- `STATUS.md` — current implementation state and next milestone
- `DECISIONS.md` — rationale for product, data, and methodology decisions
- `data/README.md` — survey dataset provenance, license, and handling notes
