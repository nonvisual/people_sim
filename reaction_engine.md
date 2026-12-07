# Reaction Engine — your text against a simulated population

**One-liner:** paste the sentence you're about to ship (announcement, headline, price email, tweet) → a validated panel of 500–2,000 simulated members reacts in seconds: reaction distribution, segment splits, verbatims from the extremes — live, re-polled as you edit the wording. When the panel is wrong, you teach it; the panel remembers.

## Origin

- Windtunnel (Round 2) promised live synthetic focus groups; LLM economics delivered 8 slow personas and a dashboard. The promise was right, the engine was wrong.
- The engine arrived: **Strands Decider 2B** — an open-source System 1 decision model. One forward pass per question battery (no generation): `choice` (pick one of N), `noul` (yes/no, 0–1), `score` (rubric rating), each with calibrated confidence. ~115 ms on a GPU, ~150 ms on a Mac, runs local, Apache 2.0.
- The Round 3 compass — *simulate snap reactions (System 1), never considered decisions (System 2)* — is now enforced by hardware: a 2B pointer-head model cannot pretend to deliberate. The honesty constraint became the architecture.
- Round 8 lenses (payer, moat vs ChatGPT, sharing) still apply: ChatGPT speculates about audiences in an essay; this measures distributions over an inspectable, persistent, *anchored* population.

## The mechanic

1. **Pick or build a population** (onboarding ladder, routed by a 3-question wizard — never a wall of options):
   - **Catalog**: predefined panels, each a published *population card* (sources, anchors passed, version, date, blind spots, grounding grade).
   - **Paste 20 messages**: raw text from anywhere → clustered into archetypes shown *with source snippets* — the recognition moment ("that is EXACTLY the guy who derails every thread").
   - **Point at a source**: subreddit, YouTube channel, GitHub repo, Slack export.
   - **Interview me**: 5-question adaptive elicitor (what do they read? what last made them angry? who disagrees with you most?) → persona distribution. Honest label: *your mental model of them, externalized* — grade D, with an upgrade nudge to paste-a-sample.
   - **Your repliers**: your own commenters/repliers — the vocal core that actually determines how a post lands.
   - All paths land at the same **panel view**: 5–8 archetype cards (name, quote, size, cares-about), grounding grade A–D, anchors known.
2. **Test**: paste text. Every member answers one decider battery — `choice` (reaction type), `noul` (would share / would be angry / would engage), `score` (intensity, trust). Output is always **comparative**: live re-poll as you edit, A/B delta maps, segment splits. Never a single verdict.
3. **Verbatims**: an LLM speaks for only the ~8 most informative members (extremes, high-variance clusters). The theater, not the measurement.
4. **Teach (the disagreement gesture)**: "my people would never react like this" → "how would they? which of your people is this about?" → the system back-fits the panel edit and *shows the inference* ("we doubled the Skeptics and added job-security anxiety — keep it?"). Every correction is stored as an anchor; the panel personalizes through use.
5. **Calibrate**: the product generates a 3-question micro-poll for your real list/community; responses auto-anchor; the panel gets a visible health score ("87% on last pulse") and a last-calibrated date with drift warnings.

## Key design decisions (settled)

- **Reaction maps, never predictions.** Outputs are snap-reaction distributions to wording, not forecasts of behavior. Stated on every card.
- **Anchors are first-class objects.** A panel's quality metric is its score against (stimulus → known reaction) pairs from: user corrections, real micro-polls, historical outcomes, and — for predefined panels — public survey microdata. Editing a panel re-runs anchors and warns about breakage.
- **Grounding grade on every output.** A: extracted from an owned corpus. B: public forum. C: demographic synthesis. D: interview-only echo. Visible always; D panels get upgrade nudges.
- **Predefined populations are distilled and validated, not generated.** Recipe: (1) archetype cards extracted from real forum text; (2) personas sampled to match real marginals (census/Eurostat/Survey); (3) anchor-validated against known survey answers before shipping; (4) published as a versioned population card. Forum text alone is never enough — forums skew; reweight to marginals.
- **Anti-sycophancy as mechanism.** Corrections show ripple effects before applying ("this flips your panel on these 3 past anchors — still sure?"). The panel must stay arguable-with, not obedient.
- **Panels are persistent assets.** Versioned, calibration history, anchor ledger — the subscription is a panel that rots without you.
- **Free public data backbone** (see Sources): SO Developer Survey, Eurobarometer/ESS/ALLBUS, Eurostat/Destatis, Pew, HN/Reddit/Steam/YouTube/GitHub, Amazon Reviews 2023, Goodreads Book Graph. Research-use licenses fine for demo; per-dataset terms re-checked before commercial use.

## The cost model (why this is now possible)

One reaction pass = one forward pass per member: state (persona card ~300 tok + stimulus ~100 tok) + battery (~150 tok) ≈ 500–700 prefill tokens, effectively zero decode.

| Tier | Panel size | Latency | Cost per test |
|---|---|---|---|
| Interactive live-edit | 200–500 | 1–3 s | ~free |
| Standard test | 1,000–2,000 | 10–60 s | 1–3 cents |
| Large study | ~10,000 | 3–10 min | 10–50 cents |
| Batch | 100,000+ | < 1 hr | a few euros |

- On one rented GPU (L4/A10G class, ~$0.5–0.75/hr): ~$0.00002–0.00005 per member-test; batched throughput makes the right column conservative. On your own Mac: $0, a 1,000-member poll in ~2–4 min.
- Same test through LLM APIs: even the cheapest tier ≈ $0.5–1 per 1,000 members (plus rate limits, minutes of latency); mid-tier ≈ $3–5. The decider is 20–100× cheaper and local/private.
- One-time panel build (LLM-generated persona cards + embedding clustering): ~$0.5–1 per panel. Monthly recalibration: pennies.
- **Default panel size: 500–2,000.** Diminishing returns beyond — the constraint is archetype quality, not member count; more members smooth the distribution, they don't deepen it.

## Known failure modes and defenses

| Failure | Defense |
|---|---|
| "Synthetic panels are astrology" | Anchors + grounding grade + confidence readouts; outputs always labeled reaction-maps, not predictions |
| Recognition bias (trusting archetypes because familiar, not accurate) | Source snippets on cards + anchor scores next to every panel |
| Echo panels (interview-built = your model reflected back) | Grade D label + upgrade nudges; anchors eventually require real data |
| Panel sycophancy via corrections | Ripple warnings + anchor-breakage alerts before applying edits |
| Mode collapse (wording tweak collapses all archetypes into one reaction) | Perturbation evals: synonym-swap → reaction-stability metric in the harness |
| Persona collapse (archetypes converge) | Distinctness floor: min embedding distance between archetype cards, tested |
| Forum skew | Reweight extracted archetypes to marginals; population cards state the skews |
| Privacy of owned corpora | Aggregate archetypes only; PII stripped; never 1:1 member personas |
| Data licensing | Research-use (GESIS etc.) for demo; Eurostat/census/CC backbone for commercial; flags per dataset |

Honest grade: product B+ (payers: comms teams, HR/internal comms, community managers, PR agencies; panels-as-asset retention); viral B+ (the dots-move-as-you-edit GIF); portfolio A (decision-model routing at population scale, population synthesis, anchor-based evals, a cost table no chat-window demo can copy).

## Architecture sketch

- **Reaction layer**: Strands Decider 2B behind its HTTP server (`/v1/systemone`), batched; question batteries defined as Pydantic schemas (Choice/Noul/Score). GPU worker (Render GPU instance or vast.ai); local dev on Mac via MLX.
- **Persona layer**: archetype extraction (embed + cluster corpus → cards with snippets); persona-card generator (cheap LLM, one-time, cached); marginals reweighting (IPF-style) for catalog panels.
- **Verbatim layer**: Claude API, ~8 calls per test, only for extreme/informative members.
- **Anchors service**: store (stimulus, expected, source), run against panel, Brier score, drift date, breakage detection on edits.
- **Aggregation**: distributions, deltas, segment maps, version ledger ("how the announcement evolved").
- **Web**: FastAPI/uv + React/Vite, SSE for live re-poll streaming, Supabase + magic link, Render. Strands Agents SDK optional as the orchestration harness.
- Tables: users, panels (grade, version, card JSONB), archetypes, members (persona card), anchors (JSONB), tests, reactions (JSONB), pulses.

## Build phases (~3–4 weekends)

1. **Engine** — decider wrapper, battery schema, aggregation, anchor runner, one hardcoded panel (German developers from the SO Survey recipe); CLI + pytest harness.
2. **Web MVP** — picker (catalog + paste-20), panel view, live reaction map with deltas, disagreement gesture; deployed. Demo link exists from here.
3. **Panel factory** — extraction pipeline for one forum source, marginals reweighting, population cards; 3 flagship panels (German developers; German/EU public; players-of-a-game or readership).
4. **Polish** — real-pulse scheduling, ripple warnings, version ledger, share cards, source connectors (YouTube/GitHub).

## Out of scope for MVP

Network agent-to-agent dynamics (mean-field waves only, via state text), considered-decision simulation (System 1 only, ever), Twitter-network import, panel marketplace, any claim of behavioral prediction.

## Verification

- `uv run pytest` green: anchor harness (catalog panels reproduce survey marginals within tolerance), perturbation stability, archetype distinctness, anchor-breakage detection, sycophancy ripple warnings fire.
- Cold start: paste 20 messages → panel in ≤10 min → first test.
- Live edit: re-poll under 3 s at 500 members on the GPU worker.
- Portfolio: the GIF (500 dots shift as one word changes), the cost table, and a population card that says "validated against Eurobarometer items, 9/12 within 3pp."

## Relations

Windtunnel's engine, finally feasible (see other_ideas.md Round 2). Round 3 compass enforced by hardware. The Negotiator elicitor transplanted into the interview path. Sibling of the Decider-section ideas (Policy Gate, AutoTriage) in other_ideas.md — same substrate, this is the consumer face.
