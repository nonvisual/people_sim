# PeopleSim — Hosted Prototype System Design

**Status:** Design proposal  
**Pricing checked:** 2026-12-06  
**Scope:** Low-cost proof of work for fewer than 100 users; not a commercial SaaS product

## 1. Product and design goals

PeopleSim lets a user test wording against a configurable mix of predefined synthetic audience groups. A user enters an idea, name, or post; selects the reaction types to measure; then receives an aggregate reaction map and a short digest of group-level differences and possible improvements.

The design must:

- Run in cloud hosting, not on the developer’s machine.
- Support simultaneous evaluations and fast inference when capacity is available.
- Evaluate many audience members in parallel through GPU batching.
- Autoscale GPU workers within explicit limits.
- Cap usage per anonymous browser/day and cap total compute spend.
- Persist only usage aggregates and short-lived quota counters—not user content or results.
- Be quick to disable and inexpensive when idle.
- Keep panels and personas predefined and maintained offline.

### Privacy caveat

Not retaining post text reduces privacy risk but does not, by itself, avoid GDPR or other privacy obligations. A hosted service still processes connection metadata, and the model provider processes submitted text transiently. Use EU regions where available, review provider contracts and data flows, minimize logs, and avoid encouraging users to submit personal data. This document is a technical design, not legal advice.

## 2. Current proposed deployment

```text
┌─────────────────────────────┐
│ Browser                     │
│ React + Vite static UI      │
│ Cloudflare Pages            │
└──────────────┬──────────────┘
               │
               ├── static assets only go to Cloudflare
               │
               └── evaluation text sent directly over HTTPS
                                  │
                                  ▼
             ┌─────────────────────────────────────┐
             │ Modal EU CPU coordinator/API        │
             │                                     │
             │ validate request + quota            │
             │ bounded RAM-only queue              │
             │ stream status/progress to browser   │
             │ dispatch within configured capacity │
             └────────────┬─────────────┬──────────┘
                          │             │
               quota and  │             │ direct synchronous HTTP
               aggregates│             │; no durable task queue
                          ▼             ▼
               ┌────────────────┐  ┌──────────────────────────┐
               │ Neon Postgres  │  │ Modal EU GPU worker pool │
               │ Frankfurt      │  │ Strands Decider 2B       │
               └────────────────┘  │ batch/microbatch members │
                                   └──────────────────────────┘
```

### Component responsibilities

1. **Cloudflare Pages:** serves the static React/Vite app. The UI sends evaluation text directly to the Modal API, not through a Cloudflare Worker or proxy. Cloudflare still processes ordinary website connection metadata.
2. **Modal CPU coordinator/API:** validates inputs, checks daily quota and the global budget in Neon, manages the bounded in-memory queue, dispatches inference requests, and streams status/results to the browser. It scales to zero when no requests are active.
3. **RAM-only queue:** an application-level bounded queue in the coordinator process. It holds the submitted stimulus only while waiting/running, with a short maximum wait/TTL. It is not PostgreSQL, Redis, or a provider’s durable background-job queue. A process restart loses queued jobs and active results; users can resubmit.
4. **Modal GPU workers:** each worker loads one pinned Strands Decider model. One evaluation is processed as a GPU batch or bounded microbatches. Separate evaluations may run on separate workers. Autoscaling is capped.
5. **Neon PostgreSQL:** persists aggregate usage and short-lived quota counters only. It never contains stimulus text, member-level results, or evaluation results.

### Queue and coordinator behavior

- The coordinator owns the application queue in process memory. Keep the coordinator to one active instance initially so queue state is not split across replicas.
- A request receives a streaming response (`text/event-stream`) with coarse states such as `queued`, `running`, and `complete`; partial updates contain only aggregate counts.
- The coordinator dispatches up to its configured in-flight limit to GPU workers. More work waits in the bounded RAM queue.
- Proposed initial limits: 20 queued evaluations, 60-second maximum queue wait, then a clear retry/capacity response. Tune after load testing.
- The browser keeps the request open while the job runs. If the connection is lost, the coordinator may cancel the job; no result history is promised.
- GPU workers are reached using direct synchronous HTTP requests. Do not use durable broker messages, Modal spawned/background calls, or Runpod queue jobs for user text unless their exact payload persistence and region behavior have been verified and accepted.
- A coordinator crash loses the volatile queue. This is intentional for the prototype and avoids silently persisting user content.

This design separates queueing from model execution: queue entries wait in coordinator RAM; active member inference runs in GPU worker memory. The provider may still have routing/operational metadata. Confirm the selected Modal Server/Endpoint invocation path does not durably retain request/response bodies.

## 3. Evaluation and parallel execution

### One evaluation

For a 100-member panel, build 100 structured model inputs and run them as a batch. If 100 inputs do not fit in GPU memory, use microbatches (for example 8, 16, or 32 at a time). The model is loaded once per worker; do not launch 100 model processes.

```text
100 sampled synthetic members
             ↓
  GPU batch / microbatches
             ↓
 per-member probabilities (RAM only)
             ↓
  aggregate by reaction and group
             ↓
 overall result + digest to browser
```

### Multiple simultaneous evaluations

- The coordinator accepts multiple user requests and buffers them only in RAM.
- GPU workers handle separate evaluation batches concurrently, one evaluation per worker initially.
- The autoscaler adds worker containers up to a configured maximum. Each new container loads its own model copy.
- When the cap is reached, jobs wait only within the bounded RAM queue; thereafter return a retry/capacity response.
- A warm worker improves first-response time but costs more. Default to zero warm GPU workers; allow a scheduled warm window for demonstrations.

Batching and horizontal scaling solve different problems:

- **Batching** improves latency/throughput for one user’s many member evaluations on a GPU.
- **More GPU worker replicas** improve throughput across different users/evaluations.
- Neither guarantees 100 simultaneous low-latency evaluations; that requires provisioned GPU capacity and a corresponding spend limit.

`strands-decider` batch/CUDA support, safe batch sizes, actual Modal autoscaling behavior, and request-body retention must be validated in the benchmark phase.

## 4. Functional requirements

### Audience setup

- **FR-01 — Anonymous entry:** users can evaluate without creating an account.
- **FR-02 — Predefined panels:** show an offline-maintained catalog of synthetic audience groups/personas, including descriptions, version, grounding notes, and known limitations.
- **FR-03 — Audience mix:** users select group ratios/counts and see the resulting panel size and proportions before running.
- **FR-04 — Sampling:** select synthetic members according to the requested group proportions. Pin the catalog/model/battery versions for the run; use deterministic sampling where practical.

### Stimulus and reactions

- **FR-05 — Stimulus types:** accept a short idea/name or pasted post text, including LinkedIn-style posts.
- **FR-06 — URL handling:** optionally accept a URL as a displayed reference only. Do not fetch arbitrary URLs in v1.
- **FR-07 — Reaction battery:** provide predefined reaction options appropriate to the stimulus, such as post react/comment/repost/engagement intent or idea/name appeal/like-dislike/confusion.
- **FR-08 — Evaluation size:** target 100 synthetic members per run initially; keep the hard limit configurable and increase only after performance/cost tests.
- **FR-09 — Evaluate:** submit the job, show queued/running/progress/completed state, and allow cancellation where supported.

### Results

- **FR-10 — Aggregate reaction map:** show expected reaction shares based on model probabilities, not only the most likely class.
- **FR-11 — Group breakdown:** show how reactions vary by selected audience group and display each group’s sample count.
- **FR-12 — Digest:** provide a concise summary of which synthetic groups were more positive/negative and rule-based suggestions for improving appeal. No generated testimonials or fabricated “real” comments.
- **FR-13 — Honest labeling:** label outputs “simulated reaction map—not a prediction of actual behavior or LinkedIn engagement.”
- **FR-14 — Variant comparison (optional v1):** compare two versions using equivalent audience compositions; count this as two evaluations against quotas and compute budgets.

### Quotas, statistics, and operations

- **FR-15 — Per-browser daily quota:** enforce configurable daily evaluation/member-compute limits using a random browser token; do not use email or IP as the quota identity.
- **FR-16 — Global spend protection:** reject new GPU work when the application’s hard daily compute budget is reached.
- **FR-17 — Aggregate usage:** persist daily totals for run count, panel/model/battery version, member count, GPU time, estimated cost, and error count.
- **FR-18 — No evaluation history:** results disappear when returned to the browser; the server does not offer saved posts, saved results, or share links in v1.
- **FR-19 — Emergency shutdown:** an operator can stop new work, drain/cancel volatile jobs, scale GPU workers to zero, and show a maintenance message.
- **FR-20 — Future data:** adding user accounts, saved inputs/results, or other user data requires a new privacy/retention decision. Do not collect future data pre-emptively.

## 5. Data and privacy design

### Persisted data

| Data | Example fields | Retention |
|---|---|---|
| Daily aggregate usage | UTC date, panel type/version, model/battery version, run count, member count, GPU milliseconds, estimated cost, error count | Long-term; avoid exposing small buckets as user-level insights |
| Daily quota counter | HMAC/hash of random browser token, UTC date, evaluation/member/compute counters, expiry | Delete after the quota period plus a short operational buffer |
| Panel catalog metadata | Static version/checksum and synthetic panel descriptions | Versioned with releases; no user-specific information |

### Never persist

- Stimulus text, URLs as submitted, prompts, or personal data in the text.
- Per-member probabilities/reactions.
- Per-evaluation aggregate results or a link between a result and its input.
- Raw browser quota token, cookies, or IP address in application logs.

The quota token is a pseudonymous identifier while its counter is retained. It can be reset by clearing browser storage and does not reliably identify a person across devices. The UI can keep it in `localStorage` and send it in a request header; the server stores only a keyed hash. This is a light abuse/cost control, not strong identity verification.

### Logging and security rules

- HTTPS only; strict CORS allowlist for the UI origin.
- Do not log request/response bodies, authorization/quota headers, cookies, model inputs/outputs, or exception messages containing user content.
- Use correlation IDs that are random and not stable across days.
- No session replay, advertising trackers, or third-party error reporting on evaluation requests.
- Model workers have no tools, browsing, or network retrieval.
- Enforce maximum text length (proposed 4,000 characters), allowed battery schema, panel-size cap, request rate limit, and timeouts.
- Use server-side secrets, least-privilege DB credentials, and TLS to the database.
- Warn users not to submit personal or sensitive information about others.
- Personas are synthetic and not representations of identifiable real people. Avoid sensitive-trait targeting.

## 6. Proposed technology stack

| Layer | Choice | Notes |
|---|---|---|
| Frontend | React, Vite, TypeScript | Static site; evaluation text posts directly to API |
| Static hosting | Cloudflare Pages | Free static assets; do not put evaluation API proxy/Worker in the content path |
| API/coordinator | Python 3.12+, FastAPI/ASGI on Modal CPU Server | Async request handling and bounded in-memory queue; scale to zero when idle |
| Queue | Bounded Python `asyncio.Queue` in coordinator memory | Volatile only; no Redis/database queue in v1 |
| Database | PostgreSQL on Neon, Frankfurt | Quota counters and aggregates only |
| ORM/migrations | SQLAlchemy 2 + Alembic | Explicit schema versioning |
| Inference | Pinned Strands Decider 2B checkpoint and battery schema | Structured decision outputs; no LLM text generation in v1 |
| GPU serving | Modal EU GPU Server/Endpoint, behind a provider-neutral worker interface | Direct synchronous HTTP; verify payload/log behavior and model batching |
| API contract | Versioned Pydantic schemas | Explicit inputs/outputs, strict validation |
| Deployment | Containerized Python services, CI deploy, environment-based configuration | Separate static UI, coordinator, GPU worker image |
| Observability | Minimal health/latency/cost aggregates | No content capture |

Keep a provider-neutral contract such as `DeciderWorker.evaluate_batch(members, stimulus, battery) -> AggregateResult` so Modal can be replaced without changing product logic.

## 7. Non-functional requirements

Targets are provisional pending actual GPU benchmarks.

### Performance and concurrency

- **NFR-01:** warm p95 for a 100-member evaluation: target ≤10 seconds.
- **NFR-02:** cold p95 including worker/model startup: target ≤60 seconds; present a warming state.
- **NFR-03:** load-test at least 10 simultaneous evaluations; then test 25/50/100 simulated clients to characterize waiting, saturation, and spend.
- **NFR-04:** initial autoscaler limit is configurable (proposed maximum 3 GPU workers for cost control; raise for a planned load test/demo). Do not promise 100-way low latency without provisioning for it.
- **NFR-05:** benchmark batch sizes 1/8/16/32/64/100 for throughput, latency, determinism, memory, and cost on the actual hosted model image.
- **NFR-06:** keep queue length/time bounded; capacity overflow returns a clear response rather than unbounded memory or spend.

### Cost controls

- **NFR-07:** proposed defaults: 100 members/run; 4,000 input characters; 20 evaluations/browser/day; request-rate limit; maximum queued jobs; maximum worker count.
- **NFR-08:** initial hard global GPU budget proposal: $5/day, implemented in the application before GPU dispatch. Confirm/update before launch.
- **NFR-09:** meter GPU-seconds and estimate cost per evaluation; reconcile with provider billing.
- **NFR-10:** provider-side budget alerts/limits are secondary controls, not a substitute for the application hard cap.
- **NFR-11:** keep GPU minimum workers at zero by default; warm only during scheduled demonstrations or if measured latency justifies it.

### Reliability and operations

- **NFR-12:** best-effort prototype availability; no SLA or durable job recovery.
- **NFR-13:** process restart may lose waiting jobs and transient results. The browser can resubmit.
- **NFR-14:** shutdown disables submissions immediately, drains/cancels in-memory work, and scales the GPU pool to zero. Usage aggregates remain available.
- **NFR-15:** no production runtime dependency on the developer’s computer.

### Privacy and safety

- **NFR-16:** all content processing occurs in memory; no durable job broker or evaluation-result table.
- **NFR-17:** use EU regions for API, DB, and GPU where available; document provider processing and log locations.
- **NFR-18:** output is a simulation of snap reactions, not a forecast of real behavior; show this in the interface and exported views.
- **NFR-19:** no real-person profiles, scraping, or arbitrary URL fetching in v1.
- **NFR-20:** provider and app logs must be inspected to verify that submitted content and quota identifiers are not retained there.

## 8. Hosting options and cost comparison

Prices checked **2026-12-06**. Prices can change and exclude applicable tax, domain costs, and provider-specific CPU/memory/egress charges. Cost per evaluation requires a hosted batch benchmark.

### Recommended low-fixed-cost prototype

| Service | Proposed plan | Indicative cost |
|---|---|---|
| Cloudflare Pages | Free static hosting | $0/month |
| Modal Starter | Scale-to-zero CPU coordinator and EU GPU worker(s); plan currently advertises $30/month compute credits | $0 base fee; variable compute after credits |
| Neon Free | Frankfurt; small PostgreSQL usage/quota database | $0 within free limits |

This can start with **no required fixed monthly hosting charge**. It trades always-on availability for cold starts and free-tier limits. Neon Free currently lists 1 GB storage and 100 CU-hours/month; track usage and upgrade before hitting limits that suspend compute/writes.

### GPU candidates

| Provider | Current published pricing/features | Fit |
|---|---|---|
| **Modal (preferred initial benchmark)** | L4 at $0.000206/GPU-second (~$0.74/GPU-hour), before CPU/memory and region multiplier; scale-to-zero, selectable processing/routing regions, Starter plan GPU concurrency limit currently 10. EU region selection has a 1.15–1.75× multiplier. | Good Python/serverless fit and low idle cost. Modal’s residency docs state Servers/Endpoints do not store request/response payloads, but application logs are stored centrally in the US. Use EU routing/compute, never log content, and avoid spawned asynchronous Functions for user payloads; verify the exact serving product and retention behavior. |
| **Runpod Serverless** | Flex workers scale to zero and are billed per second; current 24 GB GPU class is $0.75/hour. Cold-start/model-load and idle timeout are billed. | Good alternative for price/performance. Its queue and result retention behavior, plus EU processing location, need verification before accepting user text. |
| **Scaleway L4** | L4 from €0.79/hour, billed per minute; 24/7 equivalent about €575/month. | EU-hosted option for sustained or scheduled sessions; not cost-effective to keep running continuously for intermittent prototype usage. |
| **Vast.ai** | Marketplace offers vary; cheapest listings can be substantially below managed serverless rates. | Synthetic benchmark workloads only. Variable host, region, availability, and assurance make it a poor default for user-submitted text. |

### API/database alternatives

| Provider | Current published pricing/features | Fit |
|---|---|---|
| **Render, Frankfurt** | Paid small web service $7/month; paid Postgres starts at $6/month. Free web services sleep after 15 idle minutes; free Postgres expires after 30 days. | Simple fallback if an always-on API is preferred; not the cheapest idle prototype default. |
| **Neon, Frankfurt** | Free tier has 1 GB/project and 100 CU-hours/month. Launch is usage-based: $0.106/CU-hour and $0.35/GB-month; scales to zero. | Cheapest DB start for the low-volume aggregate/quota workload; set alerts and monitor free limits. |
| **Supabase** | Pro starts at $25/month and bundles additional backend services. | Convenient if auth/realtime/storage become requirements, but over-featured for the current database-only need. |

### Modal data-flow rule

Use a direct synchronous HTTP Server/Endpoint path that processes text in memory. Do not pass submitted content through Modal spawned/asynchronous Function calls or durable task queues without explicit approval. Modal’s data-residency documentation says spawned async Function payloads of any size may be stored in centralized US storage; it also warns that application logs are stored centrally in the US. No content should be written to stdout/stderr, error traces, metrics labels, or provider request logs.

### Cost model

```text
monthly total =
  static hosting
  + database compute/storage (if free limits are exceeded)
  + GPU-seconds × regional GPU rate
  + GPU worker CPU/memory time
  + egress/domain/other provider charges
```

Benchmark cold start, warm 100-member batch, and saturated multi-request runs before publishing cost-per-evaluation claims. A warm GPU left running all month is not the cheap configuration; schedule warm capacity only when needed.

## 9. Build and verification phases

1. **Batch benchmark:** verify Strands Decider CUDA batching; measure batch sizes, memory, latency, determinism, and GPU-seconds.
2. **Worker contract:** define versioned Pydantic inputs/outputs and implement the provider-neutral `DeciderWorker` interface.
3. **Queue/API prototype:** implement the bounded in-memory coordinator queue, SSE status, admission control, cancellation behavior, and restart-loss behavior.
4. **Privacy/data layer:** Neon schema for daily quotas and aggregates; verify no content in database, logs, traces, or error reporting.
5. **UI:** audience selection/composition, stimulus entry, reaction battery, run status, group-level reaction map, digest.
6. **Cloud deployment:** Cloudflare Pages + Neon Frankfurt + Modal EU coordinator/GPU worker; configure maximum replicas, secrets, and kill switch.
7. **Load/cost test:** 10, 25, 50, and 100 simulated clients; tune batch size, queue bounds, scale-out, and spend caps.
8. **Provider review:** verify current DPA, regions, payload retention, logs, and shutdown controls before real user trials.

## 10. Decisions still to confirm

- Is 100 the fixed v1 panel size or a configurable maximum?
- Are the proposed defaults (20 runs/browser/day, 100 members/run, $5/day global GPU cap) acceptable?
- Is a 60-second cold start acceptable, or should a worker be kept warm during defined hours?
- Is EU processing a hard requirement for every submitted stimulus?
- What queue limit and maximum wait should users see?
- Should a disconnected browser cancel the evaluation, or should it finish and discard the result?
- Current privacy choice: no saved results. Confirm before adding any user history.

## 11. Hosting sources

- Modal pricing: https://modal.com/pricing
- Modal data residency: https://modal.com/docs/guide/data-residency
- Modal region selection: https://modal.com/docs/guide/region-selection
- Modal scaling/concurrency: https://modal.com/docs/guide/scale and https://modal.com/docs/guide/concurrent-inputs
- Render pricing: https://render.com/pricing
- Render regions: https://render.com/docs/regions
- Render free-tier limits: https://render.com/docs/free
- Neon pricing: https://neon.com/pricing
- Neon regions: https://neon.com/docs/introduction/regions
- Supabase pricing: https://supabase.com/pricing
- Runpod Serverless pricing: https://docs.runpod.io/serverless/pricing
- Runpod GPU pricing: https://www.runpod.io/pricing
- Scaleway GPU pricing: https://www.scaleway.com/en/pricing/gpu/
- Cloudflare Pages Functions pricing: https://developers.cloudflare.com/pages/functions/pricing/
