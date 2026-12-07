# Reaction Engine v1 — user flow and requirements

Status: design draft, 2026-11-18. Source of truth for v1 scope. Context:
`reaction_engine.md` (idea), `reaction_panel_prototype.ipynb` (validated engine
mechanics and timings). This document records what was settled in the design
brainstorm and is the plan the build follows; changes go through it.

## 1. Product in one paragraph

A community manager or creator pastes a post they are about to ship, picks a
simulated audience from a catalog, and gets a reaction map in under a minute.
They edit, re-evaluate, and every version lands in a log they can diff — a lab
notebook for wording. The panel is inspectable and the evaluation is
deterministic and re-runnable, because trust is the product's hard problem.

Wedge user: community manager / creator. Deferred (v2+): live re-poll while
typing, natural-language teach gesture, anchors and auto-fit, paste-20 panel
builder, source connectors, teams, verbatim LLM voices.

## 2. User flow

### 2.1 Entry and identity — anonymous-first

1. First visit: anonymous session created silently (cookie, Supabase anonymous
   sign-in). No screen, no email. Land → paste → evaluate.
2. All v1 functionality works anonymously.
3. Non-blocking upgrade nudge after the first saved versions: "Keep your
   history across devices" → email → magic link → anonymous user upgraded in
   place, data follows (no migration).
4. Share links: unguessable tokens, view-only, no auth required.

Design rule: **identity is anonymous-first; email is an upgrade, not an
entrance.** Nothing may gate the first evaluation.

### 2.2 Posts and the iteration loop

- Home = list of posts (title, version count, latest reaction snapshot,
  shipped marker). "New post" → paste box.
- A post is a sequence of versions; versions are append-only, never
  overwritten.
- Evaluate (click-to-run): progress with streaming partial results; expected-
  share reaction distribution + per-cluster rows + extremes readout.
- Compare any two versions: text diff (left) + reaction deltas (right):
  per-reaction share, per-cluster share, engage, intensity.
- Mark a version **shipped** (v1: badge only; outcome tracking is v2).

### 2.3 Panels — catalog with cluster-quota composition

- Two catalog panels at launch: **HN / tech crowd** and **LinkedIn business
   audience**.
- A panel is three layers:
  1. **clusters** — 5–8 archetype cards (name, quote, characteristics, size);
  2. **member pool** — concrete individuals generated per cluster (cluster
     card + individual traits, subject to real marginals where available);
  3. **composition** — how many members from each cluster. *This is the dial.*
- Tuning = per-cluster count steppers (+ presets like "less engaged", which
  are saved compositions). Total panel size shown; per-cluster n visible on
  every result. No other dial exists.
- **Fork-on-tune**: catalog panels are pristine; any tune creates the user's
  versioned copy ("HN crowd v2 — your tune: −40% enthusiasts").
- Evaluations are stamped with the panel version and exact member set they
  ran; history never silently changes and never auto-reruns.

### 2.4 Feedback (v1: dials and chips only)

- Panel view → Tune (cluster counts) → panel history.
- Result view → click a cluster row → chip: "too strong / too weak / not my
  people" → adjusts the count, logged in panel history.

Hard rule: **tune the population, never the outputs.** All adjustment flows
through composition (counts) — no post-hoc scaling of reaction numbers, ever.
Dials are named audience-ward ("my audience is more skeptical"), not
output-ward ("make reactions angrier").

Echo warning: a tuned panel with no validation shows "unvalidated edits — 0
anchors" instead of any health score (anchors themselves are v2).

### 2.5 Transparency ladder (v2 scope, v1 groundwork)

1. Browse the population — every member inspectable: pseudonym, cluster,
   characteristics, their reaction in any evaluation. All members are
   synthetic and labeled as such; no real-person PII in catalog panels.
2. Per-eval snapshot — every evaluation stores member IDs, their cards at eval
   time, model version, battery definition (hash). v1 stores this from day one
   (it is cheap) even though the browser UI is v2.
3. Determinism / re-run — same snapshot + same text → identical distribution,
   re-runnable by anyone. "Run it yourself" is the answer to "is it rigged?"

## 3. Functional requirements

**Posts and versions**
- FR-1 Create/edit posts; each evaluation appends an immutable version
  (text, created, evaluation reference, shipped flag).
- FR-2 Pairwise compare of any two versions: text diff + reaction deltas.
- FR-3 Version log view per post with restore/promote and shipped marking.

**Panels**
- FR-4 Catalog with two panels; panel view shows cluster cards, grounding
  grade, member-pool size, default composition.
- FR-5 Tune composition via cluster counts + presets; fork-on-tune; panel
  versioning and history.
- FR-6 Evaluation runs against a fixed member set sampled from the pool
  according to composition; the set is stored with the evaluation.

**Evaluation**
- FR-7 One decider battery per member: choice (gut reaction, full
  probability distribution), noul (would engage), score (intensity).
- FR-8 Outputs are expected shares (mean per-member probabilities) — never
  argmax-only aggregates — plus per-cluster breakdown and extremes readout;
  every output labeled "reaction map, not a behavior prediction".
- FR-9 Progress feedback during evaluation (partial results as clusters
  complete).

**Feedback and identity**
- FR-10 Cluster chips on results adjust composition and log to panel history.
- FR-11 Anonymous sessions on first visit; magic-link upgrade; self-serve
  export and account deletion.
- FR-12 Share links: unguessable token, view-only, revocable.

## 4. Non-functional requirements

**Performance**
- NFR-1 Warm evaluation at 500 members: ≤ 30 s target, 60 s hard max.
- NFR-2 Cold (scale-up) evaluation: ≤ 90 s including container start and
  model load, with visible "warming up" state.
- NFR-3 UI interactions < 200 ms; compare/diff render < 1 s.
- Caching layers (all three): (a) result cache — identical (member set,
  text, battery, model) returns the stored evaluation; (b) cluster-prefix KV
  cache in the worker — state strings are laid out cluster → individual →
  stimulus so each cluster's expensive prefix is encoded once and reused
  across members *and across evaluations* (~halves warm prefill; needs exact
  token-prefix alignment, verified in phase 1); (c) within-ask battery
  broadcast (built into the library). One warm container during active hours.

**Abuse and spend protection**
- NFR-4 Principle: all abuse reduces to GPU-seconds; cap spend, not just
  requests. Hard gateway spend stop ($5/day default) → UI shows "daily
  capacity reached", never an error.
- NFR-5 Per-session quotas: 20 evaluations/day anonymous, 100/day upgraded;
  requests-per-minute limit; text ≤ 4,000 chars; panel ≤ 2,000 members.

**Privacy / GDPR**
- NFR-6 Entry notice: "do not paste personal data about others"; no training
  on user data; synthetic panel members only.
- NFR-7 Retention: anonymous sessions auto-purged after 30 days inactivity;
  upgraded accounts keep data until user deletes (self-serve export +
  one-click delete). No scheduled purge of active history — the version log
  is the product.
- NFR-8 Data residency: database in EU (Supabase eu-north1); transient
  inference prompts processed by the GPU worker (US region) — stated in the
  privacy note.

**Determinism and reproducibility**
- NFR-9 Evaluations are deterministic: pinned model checkpoint version,
  pinned battery definition, stored member-set snapshot; re-run reproduces
  the stored distribution bit-for-bit.
- NFR-10 Every evaluation records model version, battery hash, member
  snapshot hash, cost.

**Availability, cost, operations**
- NFR-11 Single region, best-effort (~99% monthly during beta), no on-call;
  scale-to-zero worker (Modal free tier; ~$0 at expected load of ≤ 10 users).
- NFR-12 Cost telemetry per evaluation feeds the spend cap and future
  pricing; monthly spend alert.
- NFR-13 Observability: structured logs with session/eval IDs, error
  tracking (Sentry free tier), uptime ping.
- NFR-14 Security basics: HTTPS only; SameSite cookies; 128-bit share
  tokens, revocable; secrets server-side; no PII in logs.

## 5. Architecture sketch

- **Web**: React/Vite front, FastAPI backend, Supabase Postgres (eu-north1)
  + anonymous/magic-link auth. Render deployment for the API.
- **Worker interface** (serving choice stays a deployment detail):

  ```python
  class DeciderWorker(Protocol):
      async def evaluate(self, members, stimulus, battery) -> EvalResult
  ```

  Implementations: `LocalMacWorker` (dev, mps, measured 222–245 ms/member),
  `ModalWorker` (prod: scale-to-zero GPU container, cluster-prefix KV cache,
  per-eval cost reporting). Eval queue = FastAPI background task + status
  endpoint (no separate queue service in v1).
- **State layout** (worker contract): cluster card → individual traits →
  stimulus+battery, enabling the cluster-prefix cache.
- **Model**: Strands Decider 2B (`strands-decider-2B-hobson-v21`, Apache 2.0)
  via the `strands-decider` package; battery schemas from
  `strands_decider.schema`.

**Tables**: users, posts, post_versions, catalog_panels (clusters JSONB),
panels (composition JSONB, fork lineage), panel_members (pseudonym, cluster,
card), evaluations (status, results JSONB, member_snapshot JSONB, model
version, battery hash, cost_usd), share_links.

## 6. Build phases

1. **Engine service** — `DeciderWorker` interface + Mac impl; Modal impl
   deployed; state layout + cluster-prefix cache; determinism test (re-run ==
   stored); benchmark cold/warm at 500 members; spend metering.
2. **Web MVP** — anonymous auth, posts/versions, HN catalog panel (hardcoded
   clusters), evaluate → reaction map, version log + compare.
3. **Panel factory** — HN + LinkedIn cluster extraction and member-pool
   generation with marginals; cluster-count tuning UI, fork/versioning,
   per-cluster n on results.
4. **Hardening** — quotas, spend cap, share links, export/delete, entry
   notice, observability.

## 7. Open questions

- Modal workspace spend-cap specifics (verify; fallback: our own gateway
  counter with worker kill switch).
- Whether the `strands-decider` HTTP server batches concurrent requests
  (affects ModalWorker design; benchmark in phase 1).
- KV memory sizing for cluster-prefix cache on L4 (24 GB) at 5–8 clusters.
- Share-card content and panel-preview UX (pre-commit panel browsing).
- Supabase anonymous-upgrade edge cases (multiple devices before upgrade).
