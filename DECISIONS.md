# Decision log

Record material product, data, architecture, privacy, licensing, and
methodology decisions here. Add new entries at the top. Do not erase history;
supersede a decision with a dated entry that links back to it.

## 2026-12-09 — Sample each member's reaction on re-poll

**Decision:** On each poll, draw each member's reaction independently from its
model probabilities; display the argmax separately and keep the panel fixed.
The expected-share chart remains probability-based.

**Rationale/alternatives:** `ChoiceQuestion.choice` is an argmax, so counting it
alone does not reroll outcomes. Sampling its distribution is preferred over
perturbing prompts or profiles, which would change the evidence.

**Consequence:** Counts may vary or be unanimous by chance. Draws are
uncalibrated simulations, not observed human reactions.

## 2026-12-07 — Use the 2026 survey for a German LinkedIn-use developer pilot

**Decision:** Supersede the 2022 source choice below. Use the pinned 2026
valid-response export for a local, fixed-seed 10-member panel.

**Rule/result:** Require Germany, a `Developer,` Role, finite `WorkExp > 0`,
and LinkedIn selected for past-year technology-related use. Do not filter by
Employment status. The measured cohort is **153** (30,903 public rows → 1,983
Germany → 1,135 developer roles → 1,114 positive experience → 153 LinkedIn).
Source checksums and validity caveat: `data/README.md`.

**Rationale/alternatives/consequences:** The 2026 survey directly measures
platform use, unlike 2022. Retaining employment-status variants includes
recent workers and contractors. Keep row-level data local; publish only
attributed, k=10-thresholded aggregates. The sample is self-selected, with no
feed-exposure, reaction-truth, weight, or representativeness claims. Reject
current-employment-only filtering, unsupported weights, hosted LLMs, and
free-form generated facts.

**Reference:** issue #1, https://github.com/nonvisual/people_sim/issues/1;
details in `data/README.md`.

## 2026-12-07 — Ground the PoC audience in German developer survey responses

**Decision:** The initial pilot used the 2022 Stack Overflow Germany slice for
small, reproducible developer-profile variation; it was not representative.

**Rationale/limits:** The 5,395-row slice contains developer/work attributes but
is self-selected and has no LinkedIn-use, feed-exposure, or reaction evidence.
Handwritten cards were useful only as UI fakes; other survey sources had scope
or access limitations. This source choice is superseded by the 2026 entry above.

**Handling/references:** Keep its Parquet local, exclude IDs/raw answers from
profiles, and follow `data/README.md`. See Argyle et al.
https://doi.org/10.1017/pan.2023.2 and von der Heyde et al.
https://doi.org/10.1177/08944393251337014.

## 2026-12-07 — Treat LinkedIn reactions as exploratory, not predicted behavior

**Decision:** Call outputs simulated reaction maps conditional on supplied
text, not predictions of reactions, reach, or engagement.

**Rationale/implications:** Published studies show limited alignment and do not
validate this German developer audience. Preserve “no reaction,” show
variation, and run sensitivity checks; none replaces validation with the
intended audience.

**References:** Bojić et al. (2026), https://doi.org/10.1038/s41598-026-66277-8;
dataset https://osf.io/6f3qd/overview?view_only=bddac5c47ab8426ba6e63424fe0839a2;
Bisbee et al. (2024), https://doi.org/10.1017/pan.2024.5.

## 2026-12-07 — Keep source datasets local until reuse is explicitly reviewed

**Decision:** Keep respondent-level survey data and derivatives local; publish
only justified, non-identifying aggregates with attribution.

**Rationale/alternatives:** ODbL 1.0 / DbCL 1.0 terms and sensitive answers do
not permit assuming redistribution is safe. Committing the Parquet or row-level
derivatives was rejected. See `data/README.md` and the
[ODbL](https://opendatacommons.org/licenses/odbl/1-0/) /
[DbCL](https://opendatacommons.org/licenses/dbcl/1-0/) terms.
