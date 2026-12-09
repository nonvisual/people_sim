# Agent instructions

## Project purpose

PeopleSim is a proof of concept for showing how a simulated audience might react
to wording. Its current prototype targets German software developers and
produces reaction maps, not forecasts of actual LinkedIn behavior.

Do not present synthetic personas or model outputs as real people, validated
customer research, or predictions of platform engagement. Keep uncertainty,
source coverage, and known sampling bias visible.

## Read these documents first

Before making changes, read:

1. `STATUS.md` for the verified current state, known problems, and next milestone.
2. `DECISIONS.md` for choices that should not be silently reversed.
3. `README.md` for current setup and run instructions.

`reaction_engine.md`, `design.md`, and `system_design.md` contain product and
architecture proposals. They are not proof that the described features or
infrastructure exist. Where these documents conflict, do not assume either
proposal has been implemented; record a decision before resolving the conflict.

## Current stack and conventions

- Python `>=3.12`; manage dependencies and commands with **uv**, not pip.
- Dependencies are declared in `pyproject.toml` and pinned in `uv.lock`.
- The current executable prototype is `reaction_panel_prototype.py`, in
  Jupytext percent format, with the paired
  `reaction_panel_prototype.ipynb` notebook.
- Follow the README's Jupytext workflow when editing the prototype; keep the
  Python source and notebook in sync.
- Research, product, and architecture documents currently live at the project
  root. Keep that organization unless a documented decision changes it.
- Prefer small, explicit changes. Do not introduce a web framework, service,
  database, queue, or new architecture merely because it appears in a proposal.
- Use type hints and clear names for new Python modules. Keep data preparation
  reproducible and document source, filters, and transformations.

## Data handling

- The Stack Overflow Germany Parquet file is respondent-level data. It is
  excluded by `data/.gitignore` and must remain local; **never add it to Git,
  upload it, or push it to the remote**.
- The Stack Overflow Developer Survey 2026 response CSV and schema, any
  row-level extracts, and the sampled panel under `data/generated/` are also
  local-only and ignored by Git. Never commit, upload, or push them.
- Before deriving or regenerating the 2026 panel, read `data/README.md` and
  verify the pinned source and schema checksums with `population_builder.py`.
  Use only its explicit field allowlist and documented cohort filters.
- Read `data/README.md` before using or deriving any data. Use only fields
  needed for the task and respect the source license and attribution terms.
- Do not add row-level source identifiers, direct quotes, or personal/sensitive
  survey answers to persona cards or generated artifacts without a specific,
  documented need and a review of privacy and reuse terms.
- Treat the Stack Overflow sample as self-selected developer-survey data, not a
  representative sample of German developers or LinkedIn users.
- Do not imply that a person's exposure to a LinkedIn post is known. A simulated
  reaction is conditional on the supplied stimulus, not on LinkedIn's feed or
  ranking system.

## Tests and verification

The project has a data-free pytest suite under `tests/`. Do not report tests as
passing unless they were actually run.

- Set up or refresh the environment with `uv sync`.
- Run the automated suite with `uv run pytest -q`. Tests use synthetic data and
  do not need the survey files or local model.
- Run `uv run pre-commit run --all-files` before delivery. The pinned hooks
  include Ruff lint/format, file-hygiene checks, and pytest; install them for
  future commits with `uv run pre-commit install`.
- GitHub Actions runs these data-free checks for pull requests and pushes to
  `main`; do not add respondent data or model weights to CI.
- For focused Python checks, use `uv run ruff check .` and
  `uv run ruff format --check .`.
- Regenerate the aggregate report and local 10-member panel, when relevant,
  with `uv run python population_builder.py --render-archetypes --write-panel`.
  This requires the checksum-verified local source and schema, the pinned local
  Ollama model, and a running `ollama serve`; raw inputs and the generated panel
  remain untracked.
- Run the current notebook with
  `uv run jupyter lab reaction_panel_prototype.ipynb`. The first run may
  download model weights; do not launch a full model run unless it is relevant
  to the task.
- Regenerate the notebook from its Python source with:
  `uvx jupytext reaction_panel_prototype.py --to ipynb`
- Keep tests data-free with synthetic fixtures; declare required development
  dependencies with uv and document the test command. Run focused tests and the
  full suite when practical.
- For documentation-only changes, review links, paths, and consistency with
  the inspected code and files.

## Keep project records current

Update the project records in the same change set as relevant work:

- **`STATUS.md`**: update when implementation state, known breakages, or the
  immediate next milestone changes. Keep it very concise (about 10–15 lines):
  current state, key limitations, and next milestone only.
- **`DECISIONS.md`**: append a dated entry for a material product, data,
  architecture, privacy, licensing, or methodology decision. Keep entries
  brief (usually under 20 lines), covering the decision, rationale,
  alternatives, and consequences. Put detailed methods, counts, and proof in
  the relevant project documentation or implementation plan. Do not silently
  rewrite or remove earlier decisions; supersede them with a new entry.
- **`AGENTS.md`**: update when the actual stack, repository conventions,
  verification workflow, or agent-maintenance rules change.

Do not modify `STATUS.md` just to restate unchanged status, and do not invent
test results or completed work. If a change affects none of these records, say
why no update was needed in the completion summary.

## Git issue implementation workflow

When asked to implement an issue from the configured Git hosting service:

Use the project OpenCode command `/implement-issue <issue-number>` when
available. Its build-agent coordinator must explicitly launch the
`issue-planner` subagent before implementation and the separate `pr-reviewer`
subagent after opening the pull request. If the command or either subagent is
unavailable, report the limitation rather than silently skipping that stage.

1. Retrieve the issue before changing code. Read its full description, acceptance
   criteria, labels, comments, and relevant linked issues or documents. Confirm
   the issue number and repository; do not guess if either is ambiguous.
2. Read `STATUS.md` and `DECISIONS.md` and inspect the relevant code and tests.
   Treat the issue as the requested outcome, but do not silently override
   project decisions or represent proposed features as already implemented.
   Surface conflicts or missing requirements before proceeding.
3. Ask a plan agent to write an implementation plan before implementation
   agents start. The plan must map each issue requirement to the proposed
   changes and define concrete ways to prove it is implemented: verification
   commands, expected results, and any needed artifacts or manual checks.
   Include risks, relevant data/privacy safeguards, and documentation or project
   record updates where applicable.
4. Save the plan under `docs/implementation-plans/` as
   `issue-<number>-<short-slug>.md` (create the directory if needed). Review it
   for consistency with the issue, `STATUS.md`, `DECISIONS.md`, and the code.
   Resolve material gaps before implementation. Keep the plan in the branch so
   it is committed in the pull request.
5. Once the plan is ready, assign implementation to one or more implementation
   agents. Have them follow the plan, update relevant project records, and run
   the planned checks. The coordinating agent must inspect the resulting diff
   and actual verification results; agent claims alone are not proof.
6. If implementation and checks succeed, push a feature branch and open a pull
   request against the intended base branch. Do not push directly to the
   default branch. Put the issue reference, plan link, requirement-to-proof
   summary, commands and actual results, and any limitations in the pull
   request description. Keep the plan and proof in the pull request; never
   invent or imply a check passed if it was not run.
7. After the pull request exists, ask a different, independent review agent to
   review the issue, committed plan, proof in the pull request, and code diff.
   The reviewer must not implement or modify the change. Give it only the
   narrowly scoped verification commands in
   `.opencode/agents/pr-reviewer.md`; it should run data-free tests and
   read-only checks when available, and report when local data, hardware, or
   credentials prevent a check. Have it post a PR comment with an explicit
   **PASS** or **NOT PASS** verdict, requirement-by-requirement results, proof
   sufficiency, and findings with severity and file/line references. A PASS
   requires no unresolved blocking findings and evidence for the requirements.
8. For a NOT PASS result or any blocking finding, address the findings, rerun
   affected checks, update the pull request proof, and request a fresh
   independent review. Do not describe the issue as complete while required
   proof or review findings remain unresolved.

If Git hosting access, credentials, a suitable agent, or required information
is unavailable, stop at that boundary and explain what is blocked. If the
independent reviewer can produce its review but cannot post because its
subagent session lacks GitHub write access, the coordinator may post that exact
review text using its own authenticated integration, clearly stating that the
coordinator posted on the reviewer’s behalf. Never claim the reviewer posted
it directly. If neither can post, say so. Never push respondent-level data.

## Git and remote operations

The intended remote is `https://github.com/nonvisual/people_sim.git`. The
working directory may not be a Git checkout. Inspect before using Git commands;
do not initialize, clone over, commit, or push unless the user asks for that
operation. Never push respondent-level data.
