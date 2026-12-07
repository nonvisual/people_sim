# Project status

**Last reviewed:** 2026-12-07

## Product

PeopleSim is an exploratory proof of concept that compares wording using
reaction maps from simulated audience members. The current panel is a
self-selected Stack Overflow 2026 survey cohort of German respondents with a
developer role, positive professional work experience, and reported
technology-related LinkedIn use in the past year. It does not know who would
see a post in a LinkedIn feed and does not predict actual engagement.

## Working locally

- `population_builder.py` validates the pinned 2026 response CSV and schema,
  reports aggregate filter counts and missingness, and can write a fixed-seed
  10-member panel to `data/generated/panel_2026.json`.
- The measured cohort is 153 rows after sequential counts of 30,903 published
  valid responses, 1,983 Germany, 1,135 developer-role responses, 1,114 with
  positive professional experience, and 153 with LinkedIn selected for
  technology-related use. The official CSV has no row-level validity flag; the
  builder uses the official published valid-response export.
- The source CSV, schema, and generated respondent-level panel are local-only
  and ignored by Git. Provenance, aggregate counts, filters, and privacy notes
  are in `data/README.md` and `data/population_2026_summary.json`.
- The notebook loads the local panel once and uses the same members for both
  A/B variants. Reaction categories and battery remain unchanged. The notebook
  was regenerated from its Jupytext source, and a focused 10-member A/B smoke
  test passed on the local Strands Decider. The full notebook timing run was
  not run.
- Aggregate descriptions, when requested, use a pinned local Ollama model and
  only order a closed set of aggregate claim IDs. Model prose is not used as
  population evidence; panel cards are deterministic templates.
- `uv run pytest -q` runs the data-free test suite. Python dependencies are
  managed by uv.

## Not implemented or established

- No empirical anchors compare simulated reactions with reactions from the
  intended LinkedIn developer audience.
- The survey cohort is not representative of LinkedIn users, German developers
  generally, or people exposed to a particular post.
- The survey measures reported platform use, not feed exposure or reactions to
  the prototype stimuli. Any simulated reaction remains conditional on the
  supplied text and stated profile attributes.
- No web application, hosted API, database, or deployment pipeline is present.
- `design.md` and `system_design.md` remain proposals, not evidence of
  implemented infrastructure.

## Immediate next milestone

Establish empirical anchors with consenting members of the intended audience
and evaluate the simulated reaction maps against those observations before
making any accuracy claims. Keep the current panel exploratory and preserve the
survey’s sampling, source-year, and platform-use limitations.
