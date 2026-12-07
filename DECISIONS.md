# Decision log

Record material product, data, architecture, privacy, licensing, and
methodology decisions here. Add new entries at the top. Do not erase history;
supersede a decision with a dated entry that links back to it.

## 2026-12-07 — Use the 2026 survey for a German LinkedIn-use developer pilot

**Decision:** Supersede the 2022 source choice in
“Ground the PoC audience in German developer survey responses” below. Use the
pinned official Stack Overflow Developer Survey 2026 public results export to
build a local-only, fixed-seed 10-member pilot of German respondents reporting
LinkedIn use for technology-related purposes. Describe it as an exploratory,
self-selected survey cohort, not a representative LinkedIn audience or a
prediction of actual reactions.

**Operational cohort rule:** Starting from the 30,903 rows in the published
valid-response CSV, require `Country == "Germany"`, `Role` beginning with
`"Developer,"`, finite numeric `WorkExp > 0`, and `LinkedIn` in
`CommPlatHaveWorkedWith`. The Role question asks for the current role or the
role held for most of the past year; the platform item asks about use
considerably or consistently for technology-related content or purposes in
the past year. Do not infer platform exposure from use. Do not filter by
`Employment`: this retains contractors/freelancers and recently working
developers when their role and professional-experience answers qualify, while
also meaning some student/not-employed respondents may qualify under the same
rule.

**Observed counts:** The pinned file contains 30,903 published valid responses.
The official methodology reports 39,266 recorded rows and 30,903 valid
responses (8,363 were not marked valid); the public CSV has no row-level
`valid_response` flag and omits the not-valid raw responses. The pipeline
therefore uses the official published valid-response export rather than
claiming to reproduce upstream validity screening. Sequential counts are
30,903 published rows → 1,983 Germany → 1,135 developer roles → 1,114 with
positive professional experience → **153** with the LinkedIn technology-use
selection. These counts are from the Germany-filtered intersection, not
inferred from separate published denominators.

**Source and handling:** Pin the response CSV to StackExchange/Survey commit
`9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7` (SHA-256
`ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c`) and its
schema (SHA-256
`0892967cacdac5cdd1a7668de6f5edd8947bcc0ab204b7ec3e2d81084eb00b63`). The
questionnaire is pinned to commit
`aabbed8cbfd57ca83bddb5d401d15962041fa6a6`. Keep the CSV, schema, sampled
profiles, and all respondent-level intermediates local and git-ignored; never
publish source identifiers, direct responses, or row-level cards. Commit only
reproducible code, provenance, aggregate counts, and non-identifying
descriptions, with Stack Overflow attribution and ODbL 1.0 / DbCL 1.0 notices.

**Panel and disclosure:** Select 10 eligible profiles without replacement by
seeded SHA-256 ranking (seed `2026`) over the pinned source order; retain only
observed Role and a derived coarse
WorkExp band in the local panel, with explicit provenance labels. Do not add
attitudes, motivations, or biographies. Public experience-band counts use a
minimum cell size of 10; the observed unweighted counts are 28 (0–5 years),
37 (>5–10 years), and 88 (>10 years). These are counts in a self-selected
sample, not population prevalence estimates. No weights are available or
applied.

**Aggregate text:** If readable group descriptions are generated, use only
aggregate cells meeting the minimum size and the pinned local Ollama
`qwen3:4b-instruct-2507-q4_K_M` model. The model may order a closed set of
approved factual claim IDs; application code renders fixed sentences and
rejects free-form model text. No respondent-level profiles are sent to a
model. Pin Ollama model digest
`sha256:0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`.

**Why:** Unlike the 2022 Germany Parquet, the 2026 instrument includes a direct
question about past-year technology-related community-platform use, allowing
the requested LinkedIn-use intersection to be measured. Keeping individual
profiles local and publishing only aggregate, thresholded output reduces
re-identification risk. Restricting descriptions to supported facts avoids
turning demographic attributes into invented attitudes or “voices.”

**Alternatives considered:** Retain 2022 (it has no matching LinkedIn-use
question); require current `Employment` status (would exclude qualifying
recently working people and contractors); use survey weights (none are applied
or justified for this target); send profiles to a hosted LLM or accept
free-form generated claims (rejected for privacy and unverifiable content).

**Consequences:** The eligible sample is only 153 and is self-selected.
Reaction maps remain conditional simulations; they do not establish who sees a
post, actual reactions, or representativeness. The prior 2022 decision remains
below for historical context, but no longer defines the next panel source.

**References:** `data/README.md`; issue #1:
https://github.com/nonvisual/people_sim/issues/1

## 2026-12-07 — Ground the PoC audience in German developer survey responses

**Decision:** For the next PoC milestone, use the existing Stack Overflow
Developer Survey 2022 Germany data as the primary source for constructing
developer profile variation. Keep the first panel small and reproducible. Do
not describe it as a representative LinkedIn audience.

**Why:** It is already available locally, contains 5,395 Germany-filtered
respondents, and records respondent-level developer and work attributes.
Published research provides precedent for forming synthetic profiles from
real survey respondents, including `Out of One, Many` (Argyle et al., 2023)
and Germany-focused synthetic survey work using GLES.

**Limitations:** The Stack Overflow survey is self-selected and dates from
2022. It does not establish whether respondents use LinkedIn, whether they
would see a given post, or how they actually react to it. Do not use the
resulting profiles to imply platform-specific coverage or actual behavior.

**Alternatives considered:** Hand-written personas (current prototype; useful
for exercising the reaction UI but weakly grounded); ALLBUS/GGSS personas (a
strong German general-population methodology reference, but GESIS lists the
persona add-on for academic research and teaching, so access and reuse terms
need review before adopting it); RSE survey (useful for a research-software
specialist segment, not the general developer audience).

**Handling:** Keep the existing respondent-level Parquet local and excluded
from Git. Do not upload it, push it, or put raw respondent answers or row-level
identifiers into persona descriptions.

**References:**

- Argyle et al. (2023), “Out of One, Many: Using Language Models to Simulate
  Human Samples”: https://doi.org/10.1017/pan.2023.2
- von der Heyde et al. (2025), “Vox Populi, Vox AI? Using Large Language
  Models to Estimate German Vote Choice”:
  https://doi.org/10.1177/08944393251337014
- Stack Overflow 2022 data provenance and license:
  `data/README.md`

## 2026-12-07 — Treat LinkedIn reactions as exploratory, not predicted behavior

**Decision:** Describe PeopleSim outputs as simulated reaction maps conditional
on the text shown to the panel. Do not call them predictions of actual
LinkedIn reactions, reach, or engagement.

**Why:** Reaction simulation research shows measurable but limited alignment.
Bojić et al. (2026) collected reactions from 1,511 Serbian adults to 56
controlled social-media posts, built personas at three levels of detail, and
reported modest individual-level prediction performance; a text classifier
outperformed their LLM agents on a chance-corrected metric. Their open dataset
is a useful design reference, but it is not a German developer sample, its
responses are stated reactions to study stimuli, and its reuse terms should be
checked before reusing data.

**Implications:** Keep “no reaction” as a valid response where supported, show
variation rather than only a single top choice, and run sensitivity checks
across profile detail and prompt/model settings. These checks do not replace
validation against the intended human audience.

**References:**

- Bojić et al. (2026), “Persona-prompted LLM agents achieve modest but genuine
  prediction of human social media reactions”:
  https://doi.org/10.1038/s41598-026-66277-8
- Open Science Framework dataset:
  https://osf.io/6f3qd/overview?view_only=bddac5c47ab8426ba6e63424fe0839a2
- Bisbee et al. (2024), “Synthetic Replacements for Human Survey Data? The
  Perils of Large Language Models”:
  https://doi.org/10.1017/pan.2024.5

## 2026-12-07 — Keep source datasets local until reuse is explicitly reviewed

**Decision:** Do not add respondent-level research datasets to the public
repository. Keep the Stack Overflow Parquet local and use only the minimum
fields needed to derive a panel.

**Why:** The local Stack Overflow data includes respondent-level demographic
answers. Its database license is ODbL 1.0 and individual contents are under
DbCL 1.0; its README explicitly requires local-only handling. Other candidate
datasets also have varying access and reuse terms. Public download does not by
itself establish permission to redistribute data or derived verbatim
responses.

**Alternatives considered:** Commit the Parquet to make the panel pipeline
reproducible, or publish a row-level derivative. Rejected because it would
redistribute sensitive respondent-level material and conflict with the
project's current data-handling notes.

**References:**

- `data/README.md`
- Stack Overflow ODbL 1.0:
  https://opendatacommons.org/licenses/odbl/1-0/
- Stack Overflow DbCL 1.0:
  https://opendatacommons.org/licenses/dbcl/1-0/
