# Project status

**Last reviewed:** 2026-12-07

## Product

PeopleSim is exploring a proof of concept that compares wording using reaction
maps from simulated audience members. The current audience direction is German
software developers who may use LinkedIn. The simulation does not know who
would actually see a post in a LinkedIn feed.

## Working locally

- A local 10-member panel prototype exists in
  `reaction_panel_prototype.py` and `reaction_panel_prototype.ipynb`.
- It uses Strands Decider 2B and a fixed question battery for gut reaction,
  engagement intent, and intensity; it can compare two wordings.
- The ten personas are hand-written fictional profiles. They are explicitly
  unvalidated and do not come from respondent-level source data.
- `data/stack_overflow_survey_2022_germany.parquet` is a local-only dataset
  containing 5,395 Germany-filtered responses and 79 columns. Its source,
  processing, license, checksum, and handling notes are in `data/README.md`.
  The file is excluded by `data/.gitignore` and must not be committed or
  uploaded.
- Python dependencies are managed by uv. See `README.md` for setup and notebook
  instructions.

## Not implemented or established

- No automated audience/persona construction pipeline.
- No empirical anchors comparing simulated reactions with reactions from the
  intended LinkedIn developer audience.
- No evidence that the current panel is representative of LinkedIn users,
  German developers generally, or the people who would see a particular post.
- No web application, hosted API, database, or deployment pipeline is present
  in the inspected project snapshot.
- No automated test suite was found.
- `design.md` and `system_design.md` describe proposals with differing
  assumptions; neither should be treated as the implemented architecture.

## Immediate next milestone

Replace the hand-written 10-member panel with a small, reproducible,
survey-grounded German developer panel using only justified fields from the
local Stack Overflow 2022 data. Document the selection method, source
limitations, and panel version; keep the source Parquet local. Do not claim
LinkedIn-specific representativeness or reaction accuracy. Keep this milestone
local and exploratory until a separate decision authorizes broader
implementation.
