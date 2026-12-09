# Issue #1 verification evidence

These are observed local command results from the issue branch. The CSV, schema,
and generated respondent-level panel remain local and are not part of this PR.

## Pinned source

```text
$ shasum -a 256 data/survey_results_public_2026.csv data/survey_results_schema_2026.csv
ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c  data/survey_results_public_2026.csv
0892967cacdac5cdd1a7668de6f5edd8947bcc0ab204b7ec3e2d81084eb00b63  data/survey_results_schema_2026.csv

$ wc -c data/survey_results_public_2026.csv data/survey_results_schema_2026.csv
122407316 data/survey_results_public_2026.csv
  93937 data/survey_results_schema_2026.csv
122501253 total
```

The verified CSV has 30,903 public valid-response rows. The official methodology
reports 39,266 recorded rows, 30,903 valid, and therefore 8,363 not marked valid;
those not-valid raw rows are not in the published CSV. The file has no
`valid_response` column, so the pipeline relies on the pinned public export and
does not claim to reproduce upstream screening for withheld rows.

## Cohort report

Command run:

```text
uv run python population_builder.py --source data/survey_results_public_2026.csv --schema data/survey_results_schema_2026.csv --render-archetypes --write-panel --report-output data/population_2026_summary.json
```

Observed output:

```text
Eligible cohort: 153; aggregate report: data/population_2026_summary.json
Local-only panel: data/generated/panel_2026.json
```

The committed report records the sequential counts 30,903 → 1,983 → 1,135 →
1,114 → 153, missingness for all four required source fields, and only the
experience bands meeting k=10. Re-running the command produced the same
aggregate report SHA-256:

```text
a8fb2f46134815198fc716c187d629800adb41f1bf7fe0dea2588a83389caf1f  data/population_2026_summary.json
```

Local panel audit:

```text
members=10 seed=2026 contains_source_identifier_key=False
```

The read-only `--stdout-only` mode was also run with the pinned local source and
schema; it made no repository file changes and reported:

```text
source_rows=30903 published_valid_rows=30903 cohort_size=153 steps=[1983, 1135, 1114, 153]
```

## Test and integration checks

```text
$ uv run pytest -q
.......................                                                  [100%]
23 passed in 0.09s

$ uv lock --check
Resolved 181 packages in 0.64ms

$ uv run python -m py_compile population_builder.py tests/test_population_builder.py
<exit code 0; no output>

$ uvx jupytext --to ipynb --update reaction_panel_prototype.py
[jupytext] Reading reaction_panel_prototype.py in format py
[jupytext] Unchanged reaction_panel_prototype.ipynb
```

Focused local Strands Decider A/B smoke test:

```text
Sampled A/B smoke passed: 10 independent per-member draws per variant; model top choices and intensity scores valid.
```

This used the existing reaction battery and confirmed both variants received the
same 10-member panel. The notebook’s unrelated timing cells were not run.

## Git privacy checks

```text
data/.gitignore:1:*.csv       data/survey_results_public_2026.csv
data/.gitignore:1:*.csv       data/survey_results_schema_2026.csv
data/.gitignore:2:*.parquet   data/stack_overflow_survey_2022_germany.parquet
.gitignore:14:data/generated/ data/generated/panel_2026.json

$ git ls-files data
data/.gitignore
data/README.md
data/population_2026_summary.json
```

The GitHub PR changed-file list contains no source CSV/schema, Parquet, local
panel, row-level extracts, or respondent identifiers.

## Formatting, lint, and pre-commit

The dev environment includes pinned Ruff and pre-commit dependencies. Install
the Git hook with `uv run pre-commit install`.

```text
$ uv run pre-commit validate-config
<exit code 0; no output>

$ uv run pre-commit run --all-files
trim trailing whitespace.................................................Passed
fix end of files.........................................................Passed
check yaml...............................................................Passed
check toml...............................................................Passed
check json...............................................................Passed
check for merge conflicts................................................Passed
check for added large files..............................................Passed
detect private key.......................................................Passed
ruff (legacy alias)......................................................Passed
ruff format..............................................................Passed
pytest...................................................................Passed

$ uv run ruff check .
All checks passed!

$ uv run ruff format --check .
16 files already formatted

$ uv run pre-commit install
pre-commit installed at .git/hooks/pre-commit
```

## GitHub Actions

The `Quality checks` workflow ran on PR #2 at commit `1896f26` and passed:

```text
https://github.com/nonvisual/people_sim/actions/runs/48347970954

Check lockfile                         passed
Install test and quality tools         passed
Run pre-commit checks and data-free tests passed
Ensure checks did not modify tracked files passed
```

CI installs only the development tool group; survey data and model weights are
not downloaded.
