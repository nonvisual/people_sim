---
description: Implement a Git hosting issue through the plan, proof, PR, and independent review workflow
agent: build
---

Implement Git hosting issue `$ARGUMENTS` in this repository. Follow the
repository's `AGENTS.md` Git issue implementation workflow.

Before changing code, retrieve and inspect the full issue and read `STATUS.md`
and `DECISIONS.md`. Then explicitly launch the `issue-planner` subagent and
wait for its plan at `docs/implementation-plans/issue-<number>-<short-slug>.md`.
Review the plan against the issue and project records before implementing.
Keep the plan in the pull request.

Implement the agreed plan, run its verification steps, inspect the actual
diff/results, and open a pull request only after implementation and checks
succeed. Include requirement-to-proof evidence in the pull request description.
After the pull request exists, explicitly launch the separate `pr-reviewer`
subagent with the issue, plan path, pull request URL, and proof details. Wait
for its review and ensure it posts a **PASS** or **NOT PASS** comment. If the
review is NOT PASS, address blocking findings, rerun affected checks, update
the proof, and request a fresh independent review.

Do not skip a stage or claim an action succeeded without verifying it. If the
issue, agent, Git hosting access, credentials, or required proof is unavailable,
stop at that boundary and report what is blocked.
