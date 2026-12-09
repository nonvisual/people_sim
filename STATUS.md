# Project status

**Last reviewed:** 2026-12-07

PeopleSim produces exploratory reaction maps, not forecasts of LinkedIn
behavior.

## Current

- `population_builder.py` builds a fixed-seed 10-member panel from the pinned
  2026 survey. The measured Germany/developer/LinkedIn-use cohort is 153.
- Source CSV, schema, and row-level panel stay local and git-ignored; see
  `data/README.md` and `data/population_2026_summary.json`.
- Pytest suite: 23 passed. Focused 10-member A/B smoke test passed; re-polls
  independently sample each member from its model probabilities. Full notebook
  timing cells were not run; probabilities are not calibrated.

## Limitations

- Self-selected survey; not representative of German developers or LinkedIn
  users. Reported platform use does not establish feed exposure.
- No empirical reaction anchors or evidence of reaction accuracy.
- No hosted app, API, database, or deployment pipeline.

## Next milestone

Evaluate simulated reactions against consenting members of the intended
audience before making accuracy claims.
