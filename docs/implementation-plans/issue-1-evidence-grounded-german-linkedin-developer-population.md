# Implementation plan: Issue #1 — evidence-grounded German LinkedIn developer population

**Issue:** [#1 — Build the first evidence-grounded German LinkedIn developer population](https://github.com/nonvisual/people_sim/issues/1)
**Repository:** `nonvisual/people_sim`
**Planning status:** Implementation and verification are complete in PR #2. This plan records the issue-grounded requirements and the proof used to verify them.

## Goal

Replace the prototype's hand-written, grounding-grade-D personas with a reproducible, fixed-seed, 10-member exploratory panel grounded in the official Stack Overflow Developer Survey 2026. The target cohort is respondents whose actual survey answers establish Germany, professional/currently or recently working software-developer status, and selection of LinkedIn in the past-year community-platform question. Use only a minimal, justified set of directly reported profile fields. Any readable archetype text may be rendered by an offline LLM only from aggregate, non-identifying evidence and must be validated against its structured evidence.

This is not a representative sample of German developers or LinkedIn members; it does not indicate who sees a post, measure actual reactions, or predict LinkedIn engagement. Keep respondent-level data and derivatives local and out of Git.

## Issue context and inspected state

- The issue is open, has no labels and no comments, and includes the scope and ten acceptance criteria copied into the matrix below. No linked issue was identified; linked survey references were reviewed.
- The issue reports separate published denominators; they do not establish the Germany + developer + LinkedIn intersection. The pinned source was analyzed locally and the measured intersection is 153; the count is not inferred from the separate denominators.
- The official methodology page describes 39,266 recorded rows (June 23–August 5, 2026), 30,903 valid responses, the consent/employment primary inclusion rule, and a substantive-response recovery rule. The official archive README points to the response CSV, schema CSV, questionnaire, and licensing notice.
- The response CSV and schema were downloaded locally from archive commit `9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7`; checksums match the published LFS objects: CSV `ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c` (122,407,316 bytes) and schema `0892967cacdac5cdd1a7668de6f5edd8947bcc0ab204b7ec3e2d81084eb00b63` (93,937 bytes). Questionnaire fields were reviewed at release commit `aabbed8cbfd57ca83bddb5d401d15962041fa6a6`.
- The public valid-response CSV contains 30,903 rows and no `valid_response` column. The official methodology reports 39,266 recorded rows and 30,903 valid responses; the published CSV is used as the official valid-response export, and the pipeline does not claim to reproduce upstream screening on withheld invalid responses.
- The project is Python >=3.12, uses `uv`, and maintains a Jupytext Python source and paired notebook. The panel now loads from a local generated artifact; both A/B evaluations use the same loaded panel and the reaction categories remain unchanged.
- `STATUS.md` and `DECISIONS.md` previously selected the 2022 source. Issue #1 expressly requires a dated superseding `DECISIONS.md` entry with the computed intersection count; the new entry records the measured 153 and its caveats without removing the earlier decision.
- The GitHub repository was empty. To support the requested PR, a new sibling checkout was populated from the inspected local project snapshot with a root `.gitignore`; respondent data and local environment files were excluded. Baseline `5846653` was pushed to `main`; implementation is on `feat/issue-1-evidence-grounded-population`.

## Acceptance criteria → intended change → proof

| # | Acceptance criterion (issue wording, summarized without adding requirements) | Intended change | Concrete proof / expected result |
|---|---|---|---|
| 1 | Review the source schema and methodology; document actual fields and exact filter labels. | Add a source/methodology record in `data/README.md` (or a linked population-method document) based on the pinned 2026 schema, questionnaire and methodology. Record exact column names, answer labels, valid-response definition, field provenance, license/attribution, source version/checksum, and any interpretation of “recently working.” Do not choose fields until schema review. | Manual comparison of the committed field/label table against the pinned source schema, question YAML and methodology. The record must identify the exact selected fields/labels and explain their meaning; reviewers must be able to trace them back to those sources. |
| 2 | Reproducible filters report source rows, valid rows, each filter/exclusion count, missingness and final Germany + developer + LinkedIn cohort size. | Add a small typed Python pipeline/CLI that verifies the pinned CSV and schema, uses the official published valid-response export, applies documented filters, and emits aggregate counts and missingness. | `uv run python population_builder.py --source data/survey_results_public_2026.csv --schema data/survey_results_schema_2026.csv --report-output data/population_2026_summary.json` produced 30,903 published valid rows and sequential counts 30,903 → 1,983 → 1,135 → 1,114 → 153. Both source hashes were verified; report contains counts/missingness only. |
| 3 | If the target intersection is too small for meaningful segments, say so and do not fabricate prevalence. | Use k=10 suppression for public experience bands; do not report small role cross-tabs or population prevalence. | `data/population_2026_summary.json` reports only the three experience bands with n=28, 37, and 88; tests verify a below-threshold group is omitted. |
| 4 | Regenerate a fixed-seed 10-member pilot from local source without storing source data in the repository. | Select 10 eligible profiles without replacement by seeded SHA-256 ranking over pinned source order. Preserve only observed Role and a derived coarse WorkExp band in the local panel artifact. | `uv run python population_builder.py --source data/survey_results_public_2026.csv --schema data/survey_results_schema_2026.csv --write-panel` produced 10 members. Unit tests verify same-seed reproducibility and different-seed selection. `git check-ignore` confirms CSV, schema, and generated panel paths are ignored. |
| 5 | Label every profile/archetype field observed, derived, generated or unknown; prevent unsupported LLM demographic/psychological claims. | Panel attributes carry `observed`, `derived`, `generated`, or `unknown` provenance. Role and experience-band cards use only an observed value, a derived band, and a fixed template. | Unit tests verify provenance labels and that no row identifier, private field, attitude, or motivation is serialized. The local sample was audited to contain 10 members and no identifier key. |
| 6 | LLM input is aggregate and non-identifying; validate generated text and record model/prompt provenance. | The pinned local model receives only thresholded experience-band counts and allowed claim IDs; it returns claim ordering only. Code renders the fixed claim sentences and rejects unapproved output. | `data/population_2026_summary.json` records model digest, prompt version, and validation status. The actual generated report contains only groups with n≥10. A data-free test checks no row fields/IDs enter the prompt and rejects an unknown claim. |
| 7 | The prototype loads the generated panel and runs its existing battery and A/B comparison. | Load the local artifact once and pass the same panel object to both variants; independently sample each member’s reaction from their probability distribution while retaining the model argmax. Regenerate the paired Jupytext notebook. | Unit tests cover categorical draws and fixed A/B panel membership. A focused local Strands Decider smoke test passed for both variants across all 10 members with independent per-member draws; the notebook timing cells were not run. |
| 8 | Tests cover filtering, missing/invalid values, deterministic sampling, allowlisting, LLM-output validation, and no accidental row-ID/source-data export. | Add focused pytest tests with synthetic data; declare pytest in the uv dev group. | `uv run pytest -q`: 23 tests passed. `uv lock --check` completed successfully. Tests cover filter counts/missing values, CSV/schema checksum failure, overwrite protection, reproducible panel selection, categorical reaction sampling (including zero-probability options), provenance/allowlisting, fixed A/B membership, aggregate-only LLM contract, k-suppression, identifier rejection, stdout-only report mode, and Git ignore/tracking rules. |
| 9 | Documentation accurately states self-selection, year, platform-use question scope, no exposure/reaction data, and non-representativeness. | Update `README.md`, `data/README.md`, and a durable method/provenance document or panel card. Explain that the platform item asks about technology-related purposes in the past year, is self-reported, is not LinkedIn feed exposure, and that outputs are exploratory simulated reaction maps rather than real behavior. Include sample limits, missingness, field labels, selection method and source attribution. | Documentation review against the pinned source/methodology and produced aggregate report; confirm all caveats appear on the panel description and run instructions and no claim of representativeness/prediction exists. |
| 10 | No raw respondent-level data or identifiers are tracked by Git. | Keep raw CSV/schema and generated row-level panel under local-only ignore rules. | `git check-ignore -v` confirmed both CSVs and `data/generated/panel_2026.json` are ignored; `git ls-files data` lists only `data/README.md` and `data/.gitignore`. Raw source and sampled panel are absent from the staged/committed diff. |

## Proposed implementation sequence and files

1. **Unblock and pin source.** Obtain the official 2026 response CSV and schema/questionnaire locally through an authorized download. Check official archive license and methodology; record release/tag or immutable commit, archive URLs, download time and verified file SHA-256. Avoid following a moving `main` reference as the reproducibility pin. Do not proceed to cohort computation if local source is missing, incomplete, checksum-mismatched, or schema/questionnaire do not establish the needed meanings.
2. **Schema and cohort specification.** Review the actual 2026 schema and question definitions. Decide the precise operational rule for professional/currently or recently working developer, including contractors/freelancers only where supported by survey fields. Resolve whether the official published valid-response indicator/source extract is present and how it relates to the methodology's two-part validity rule. Document missing/invalid handling and sequential filter denominators.
3. **Pipeline and privacy boundary.** Likely add a small flat Python module/CLI (e.g. `population_builder.py`) and a versioned allowlist/config in the existing project style; do not add a framework, service, database, or new architecture. Keep source and row-level intermediates in an explicitly ignored local directory. Emit only approved aggregate counts/provenance and the minimal safe panel artifact. Add tests in `tests/` with synthetic fixtures. Adjust `pyproject.toml` and `uv.lock` only for required dependencies (pytest and, if needed, a narrowly justified LLM client).
4. **Intersection decision and selection.** Compute actual cohort size, missingness and candidate segment counts before choosing strata/archetypes. Apply a predeclared small-cell suppression/minimum-size rule. If cohort is insufficient, stop segmentation and document limitation; do not alter filters to meet a desired panel size. Use fixed seed and preserve joint profiles without publishing row-level records.
5. **Aggregate archetype text.** Use only approved aggregate evidence; never pass raw rows, IDs, direct answers or row-level derived profiles to a model. Choose a strictly offline model/runtime only if available, record model/checkpoint and prompt versions, validate generated wording against structured evidence, and mark unknown attributes. If no suitable offline model is available or output cannot be reliably checked, stop the generated-text portion and ask the coordinator/product owner rather than substituting unreviewed claims.
6. **Prototype integration.** Adapt the current panel input in `reaction_panel_prototype.py` to load the checked panel artifact while leaving the reaction battery/model path untouched. Keep A/B panel membership fixed. Regenerate `reaction_panel_prototype.ipynb` with the README command.
7. **Docs and project records.** Update `README.md`, `data/README.md`, and a panel/methodology/provenance document. Append a dated `DECISIONS.md` entry at the top explicitly superseding the 2022 source decision; include the computed intersection count and caveats, explain rationale/alternatives/consequences, and link back to the 2022 entry. Update `STATUS.md` to reflect actual implemented state and immediate next milestone only after verification. Update `AGENTS.md` only if actual workflow/conventions change. Never report planned checks as completed.
8. **Verification and release safeguards.** Use the prepared issue checkout; inspect generated artifacts and staged diff. If a target repository is empty, establish a baseline only with explicit user authorization. Never commit/upload/push source data, row-level data, or sensitive outputs.

### Likely files

- Existing: `reaction_panel_prototype.py`, `reaction_panel_prototype.ipynb`, `README.md`, `data/README.md`, `data/.gitignore`, `STATUS.md`, `DECISIONS.md`, `pyproject.toml`, `uv.lock`.
- Proposed (subject to schema review): `population_builder.py` or a small importable module; `tests/test_population_builder.py` and focused tests for sampling/render validation; a concise `docs/` methodology/panel provenance file if it is useful and consistent with the existing root-document convention.
- Local-only generated paths should be explicitly ignored. Keep aggregate, non-identifying outputs separate from respondent-level intermediates.

## Verification commands and expected outcomes

These checks define the proof expected in the pull request; executed results are
summarized in the final proof section below.

1. `uv sync` — resolves the declared environment and installs the pinned project/test dependencies.
2. `uv run pytest -q` — all data-free unit tests pass; covers filter/missingness, deterministic selection, allowlisting, aggregate-only LLM contract/output validation, and output sanitization.
3. `uv run python population_builder.py --source data/survey_results_public_2026.csv --schema data/survey_results_schema_2026.csv --render-archetypes --write-panel --report-output data/population_2026_summary.json` — validates checksums, produces the aggregate report, and writes the local panel.
4. Repeat panel generation with seed `2026` — same 10-member panel; tests also verify deterministic selection and that no source identifiers are serialized.
5. `uvx jupytext reaction_panel_prototype.py --to ipynb` — regenerates the paired notebook; review confirms obsolete fictional profile cards are absent.
6. If local reaction weights/runtime are available, run one local A/B smoke test on the fixed panel. Expected: unchanged reaction categories/battery and same panel for both variants. Do not launch timing loops or a full notebook run.
7. `git status --short --untracked-files=all`, `git ls-files data`, and `git check-ignore -v` on raw and generated paths — no raw CSV/Parquet, schema CSV, panel artifact, row-level extracts, or identifiers are tracked. Inspect staged diff and PR contents before publishing.
8. Manual source and artifact audit — verify exact selected field names/labels against the pinned 2026 schema/questionnaire, validity logic against methodology, license/attribution, suppressions, aggregate-only model input, panel caveats, and the required computed intersection in the dated decision record.

## Risks, dependencies, and safeguards

- **Validity rule:** the public CSV has no row-level `valid_response` field and contains the official 30,903 valid responses. The code pins this public export and documents that it does not reproduce upstream filtering for withheld invalid records.
- **Eligibility interpretation:** use the exact Role question window (current or role held most in the past year) plus positive `WorkExp`; do not filter by current Employment status. This includes contractors/freelancers and may include other employment statuses if the role and professional experience qualify.
- **Intersection and small-cell risk:** the measured intersection is 153. Public experience-band counts are reported only at or above k=10. No role-by-experience cross-tab or unsupported population prevalence is published.
- **Privacy/re-identification:** row IDs are never retained in generated profiles; selected joint profiles and source CSV/schema stay local and ignored. Only the minimal role and coarse experience band are included in local panel cards. The aggregate model input contains only thresholded counts and claim IDs.
- **License and provenance:** the source database is ODbL 1.0 and individual contents DbCL 1.0. The source and schema commits/checksums and Stack Exchange attribution are recorded in `data/README.md` and the aggregate report. Raw inputs are not included in the repository.
- **LLM boundary:** an installed local Ollama Qwen3 model is pinned by digest. It only orders approved aggregate claim IDs; code renders fixed factual sentences and rejects other output. The reaction model is not used to write profile facts.
- **Tooling/tests:** the new pytest suite uses synthetic rows and does not require the source files or either model. Use uv. The notebook source and paired notebook are both updated.

## Project-record updates

- `DECISIONS.md`: required dated superseding decision, linked to the 2022 choice, including the actual computed intersection count (only after source-based computation) and self-selection/platform-use/non-representativeness caveats.
- `STATUS.md`: revise current data source, panel implementation state, known limitations and next milestone after the work is actually implemented; retain concise status.
- `README.md` and `data/README.md`: required user-facing execution, source/schema/methodology, exact filters, validity, counts/missingness, attribution/license and privacy instructions.
- `AGENTS.md`: update only if the workflow/conventions genuinely change (e.g. new verified data-generation or test procedure).

## Resolved planning questions

1. **Source:** Downloaded the official 2026 CSV/schema locally from the pinned archive commit; both checksums and sizes match the published LFS objects.
2. **Developer eligibility:** `Role` begins with `Developer,` and `WorkExp` is finite and greater than zero; current Employment status does not exclude qualifying contractors or recently working respondents.
3. **Validity:** The official public CSV is the 30,903-row valid-response export and has no validity flag. Upstream methodology counts are cited; withheld invalid responses are not reprocessed.
4. **Small cells:** Use k=10 suppression for public experience-band summaries; the resulting published bands have counts 28, 37, and 88.
5. **Offline renderer:** Use local Ollama `qwen3:4b-instruct-2507-q4_K_M`, pinned by the digest in `data/README.md`. The model orders approved aggregate claim IDs only.
6. **Repository:** The original GitHub repository was empty. A new clone was populated safely from the inspected project snapshot, with respondent-level data excluded; a baseline is now on `main` and implementation is on the issue branch.

## Readiness assessment

**Implementation checks are complete in PR #2.** Source/schema and repository-boundary blockers have been resolved. The measured cohort, public aggregate report, local panel, tests, and focused A/B smoke test are verified. A previous independent review returned PASS; the per-member reroll change is awaiting fresh review.

## Verified proof recorded

- Downloaded the official source CSV and schema from pinned archive commit
  `9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7`; SHA-256 and byte sizes match the
  published objects. The questionnaire was reviewed at release commit
  `aabbed8cbfd57ca83bddb5d401d15962041fa6a6`.
- Ran the builder against the downloaded files with checksum validation. The
  report contains 30,903 published valid rows, the sequential filter counts
  30,903 → 1,983 → 1,135 → 1,114 → 153, and missingness for all four required
  fields. It separately records 39,266 methodology rows, 30,903 valid, and
  8,363 not marked valid (not present in the published CSV).
  `data/population_2026_summary.json` contains aggregate counts and thresholded
  experience bands only; repeated generation produced the same aggregate
  report SHA-256 `a8fb2f46134815198fc716c187d629800adb41f1bf7fe0dea2588a83389caf1f`.
- Generated the local panel with seed `2026`; it contains 10 members and no
  source identifier keys. `git check-ignore -v` confirmed the source CSV,
  schema CSV, and generated panel are ignored. The aggregate summary
  `data/population_2026_summary.json` contains no row-level fields and is the
  only survey-derived artifact intended for the PR.
- Ran the pinned local Ollama renderer. Its report records the model digest,
  prompt version, and claim validation; the model received only aggregate band
  counts and allowed claim IDs.
- `uv run pytest -q`: **23 passed**. `uv lock --check` succeeded.
  `uv run pre-commit run --all-files` passed Ruff, file-hygiene checks, and
  pytest; Ruff format/check also passed.
  `uv run python -m py_compile population_builder.py tests/test_population_builder.py`
  succeeded.
- Regenerated `reaction_panel_prototype.ipynb` from its Jupytext source and
  verified obsolete fictional profile names/cards are absent. A focused
  10-member A/B smoke test passed on MPS; each member's reaction was sampled
  from its probabilities and the Strands battery/categories were unchanged.
  The full notebook timing cells were not run.
- Strands `ChoiceQuestion` returns an argmax plus option probabilities. The
  2026-12-09 decision records the reroll correction: sample one reaction
  independently per member from those probabilities, retain the argmax for
  comparison, and label draws as uncalibrated. A new review is pending for this
  change.
- This GitHub repository was initially empty. Baseline `5846653` is now on
  `main`; the issue implementation is on
  `feat/issue-1-evidence-grounded-population`. PR #2 contains this plan and
  proof summary; its earlier reviewer comment is a separate PR record.
