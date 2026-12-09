# Decision log

Record material product, data, architecture, privacy, licensing, and
methodology decisions here. Add new entries at the top. Do not erase history;
supersede a decision with a dated entry that links back to it.

## 2026-12-09 — Sample each member's reaction on re-poll

**Decision:** Keep each member's model probability distribution, but draw one
reaction independently from it on every poll. Show the model's argmax choice
separately. Rerolls keep the same panel and stimulus unless edited.

**Why:** Strands `ChoiceQuestion` returns both an argmax and per-option
probabilities. Counting argmax labels alone can make every member appear to
choose the same reaction and does not reroll outcomes.

**Alternatives:** Keep argmax counts (not a reroll), or perturb prompts/re-query
for different model outputs (changes the evidence). Sampling exposes the
provided distribution while retaining the expected-share chart.

**Consequences:** Re-polls can vary or still be unanimous by chance. Sampled
counts are illustrative, uncalibrated model draws—not observed human reactions.

## 2026-12-07 — Use the 2026 survey for a German LinkedIn-use developer pilot

**Decision:** Supersede the 2022 source choice below. Use the pinned 2026 public
valid-response export for a local, fixed-seed 10-member panel.

**Rule and result:** `Country == Germany`, `Role` begins `Developer,`, finite
`WorkExp > 0`, and LinkedIn selected in `CommPlatHaveWorkedWith` (past-year
technology-related use). `Employment` is not a filter. The measured cohort is
153: 30,903 public rows → 1,983 Germany → 1,135 developer roles → 1,114 positive
experience → 153 LinkedIn selections. The public CSV contains valid responses
only; see `data/README.md` for methodology counts and checksums.

**Rationale and consequences:** The 2026 survey directly measures platform use;
the 2022 survey does not. Keep source and row-level profiles local, publish only
thresholded aggregates (k=10), and attribute under ODbL 1.0 / DbCL 1.0. Use a
local aggregate-only LLM renderer. The cohort is self-selected and establishes
neither feed exposure nor actual reactions; no weights or representativeness
claims are used.

**Alternatives:** Retain 2022 (no LinkedIn-use item), filter on current
employment (excludes some recent workers/contractors), apply unsupported
weights, or use hosted/free-form LLM output (privacy and fabrication risks).

**Reference:** issue #1, https://github.com/nonvisual/people_sim/issues/1;
details and provenance in `data/README.md`.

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
