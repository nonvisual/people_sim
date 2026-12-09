# Survey data: provenance and local handling

## Stack Overflow Developer Survey 2026 — German LinkedIn-use developer cohort

### Source and schema

- Publisher: Stack Exchange / Stack Overflow.
- Public responses: [2026 survey archive](https://github.com/StackExchange/Survey/tree/9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7/packages/archive/2026).
- Immutable archive commit: `9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7`.
- Questionnaire: [2026 question bank](https://github.com/StackExchange/Survey/tree/aabbed8cbfd57ca83bddb5d401d15962041fa6a6/questions), commit `aabbed8cbfd57ca83bddb5d401d15962041fa6a6`.
- Methodology and validity description: [2026 methodology](https://survey.stackoverflow.co/2026/methodology).
- Downloaded locally on 2026-12-07 to `data/survey_results_public_2026.csv`.
- CSV size: 122,407,316 bytes.
- CSV SHA-256: `ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c`.
- Schema file: `data/survey_results_schema_2026.csv`, 93,937 bytes.
- Schema SHA-256: `0892967cacdac5cdd1a7668de6f5edd8947bcc0ab204b7ec3e2d81084eb00b63`.
- License: ODbL 1.0; individual contents DbCL 1.0.
- Attribution: Stack Overflow Developer Survey, Stack Exchange Inc.

The public CSV contains 30,903 published valid responses. The methodology
reports 39,266 recorded rows, of which 30,903 were marked valid (8,363 were not
marked valid). The public CSV has no `valid_response` column and does not
include the not-valid raw responses; this project uses the official published
valid-response export and does not claim to re-run the upstream validity
screen.

### Exact cohort rule and counts

The pipeline uses only these source fields:

| Field | Survey meaning / exact rule | Missing in public export |
| --- | --- | ---: |
| `Country` | “Where do you live?”; exact answer `Germany` | 9,533 |
| `Role` | Current role, or role held for most of the past year; starts with `Developer,` | 5,136 |
| `WorkExp` | Total years working professionally; finite numeric value greater than zero | 6,296 |
| `CommPlatHaveWorkedWith` | “Worked with” selection for the past year in the community-platform question; includes exact option `LinkedIn` | 20,237 |

The `Role` prefix selects the instrument’s developer categories: AI apps or
physical AI, back-end, desktop or enterprise applications, embedded applications
or devices, front-end, full-stack, game or graphics, mobile, and QA or test.
`WorkExp > 0` requires positive reported professional experience. The `Employment`
field is not an exclusion: eligible independent contractors and freelancers are
retained, as are respondents with other employment answers when their role and
professional experience meet the rule. This is a transparent operational
definition of a current/recent professional developer, not a claim that the
survey’s role labels establish a person’s entire work history.

The platform question asks which platforms respondents used **considerably or
consistently** for technology-related content or purposes in the past year.
The selection does not mean they saw a LinkedIn post or had any particular feed
exposure.

| Sequential filter | Included | Excluded at this step |
| --- | ---: | ---: |
| Published valid-response CSV rows | 30,903 | — |
| `Country == "Germany"` | 1,983 | 28,920 |
| `Role` begins with `"Developer,"` | 1,135 | 848 |
| Finite `WorkExp > 0` | 1,114 | 21 |
| `LinkedIn` selected in `CommPlatHaveWorkedWith` | **153** | 961 |

Blank cells and the literal `NA` are treated as missing. Counts above are
computed from the pinned CSV, not inferred from the separately published
country and platform denominators. The 153-person intersection is a
self-selected survey cohort, not a representative sample of German developers,
LinkedIn users, or people exposed to any post.

The pilot contains 10 profiles selected without replacement by seeded
SHA-256 ranking (seed `2026`) over the pinned eligible-row order.
The panel file is generated locally at `data/generated/panel_2026.json`; it
contains row-derived profile combinations and is excluded from Git. Public
experience-band summaries use a minimum cell size of 10 and are unweighted
sample counts, not population prevalence estimates. No raw response IDs,
direct quotes, compensation, precise location, or sensitive demographic fields
are used in panel profiles.

Panel fields carry provenance labels: country, role, and the LinkedIn-use
selection are observed; the experience band is derived; the display label,
generic archetype label, and fixed card are generated; attitudes and motivations
are unknown. Public aggregate descriptions similarly label the experience band
as derived, the count as observed, and the fixed-claim description as generated.
On re-poll, each member's reaction is sampled independently from that member's
model probabilities; the argmax is displayed separately. These probabilities
are not calibrated human-reaction estimates.

### Aggregate writing aid

Optional aggregate descriptions use the local Ollama model
`qwen3:4b-instruct-2507-q4_K_M` with Ollama model digest
`sha256:0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`.
Only experience-band aggregates with at least 10 eligible responses are supplied
to the model. The model returns an ordering of fixed, allowlisted factual claim
IDs; application code assembles the final sentences from those approved claims.
Free-form model text is rejected. No respondent rows or selected panel profiles
are sent to the model. Panel cards themselves use a fixed code template.

### Download and reproduce locally

The raw files are covered by `data/.gitignore`; do not commit, upload, or push
them. Download from the pinned archive commit and verify the checksums:

```bash
curl --fail --location --output data/survey_results_public_2026.csv \
  https://media.githubusercontent.com/media/StackExchange/Survey/9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7/packages/archive/2026/survey_results_public.csv
curl --fail --location --output data/survey_results_schema_2026.csv \
  https://media.githubusercontent.com/media/StackExchange/Survey/9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7/packages/archive/2026/survey_results_schema.csv
shasum -a 256 data/survey_results_public_2026.csv data/survey_results_schema_2026.csv
```

Generate the aggregate report and local panel with the pinned local renderer:

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
# In a separate terminal, if Ollama is not already running:
ollama serve
uv run python population_builder.py --render-archetypes --write-panel
```

The builder validates source and schema checksums before processing. It prints
only aggregate counts; the panel file is local-only. Tests use synthetic rows
and do not need either CSV, the local model, or model weights.

## Stack Overflow Developer Survey 2022 — Germany

## Dataset

`stack_overflow_survey_2022_germany.parquet` contains the official 2022
Stack Overflow Developer Survey responses for rows where `Country` is exactly
`Germany`. All 79 source columns are retained as strings, with empty CSV cells
preserved as empty strings; the Parquet file uses Zstandard compression.

| Measure | Value |
| --- | ---: |
| Source CSV rows | 73,268 |
| Germany rows retained | 5,395 |
| Columns | 79 |
| Parquet size | 796,687 bytes |

## Provenance

- Publisher: Stack Overflow / Stack Exchange
- Responses: [official 2022 results](https://github.com/StackExchange/Survey/blob/main/packages/archive/2022/results.csv)
- Schema: [official 2022 schema](https://github.com/StackExchange/Survey/blob/main/packages/archive/2022/schema.csv)
- Downloaded: 2026-12-07
- Filter: `Country == "Germany"` (exact string match)
- Source object size: 108,829,270 bytes
- Source SHA-256 (also the Git LFS object ID): `adcbfc17e2a91bb8fe5e09665c55e20df3b5b7c69f2cdbad1f6c3771e220f034`
- Output SHA-256: `53a571d6a557bbe8fe8c9129b7ea7f398de7724a37f52e0b570e419db1ec323a`
- The unfiltered source CSV was downloaded to a temporary directory and is not
  included in this project folder.

## License and handling

The survey database is released under the
[Open Data Commons Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/);
individual contents are under the
[Database Contents License (DbCL) 1.0](https://opendatacommons.org/licenses/dbcl/1-0/).
Attribution: Stack Overflow Developer Survey 2022, Stack Exchange.
Review the license terms before sharing or publishing any adaptations.

This is respondent-level survey data and includes personal/sensitive
demographic answers. The Parquet file is excluded by this directory's
`.gitignore`; keep it local and do not redistribute it. Use only fields needed
for analysis when deriving any panel data.
