# %% [markdown]
# # Reaction Engine — local prototype (10-member panel)
#
# From `reaction_engine.md`: paste text → a simulated panel reacts → reaction distribution,
# per-member splits, A/B deltas between two wordings. Live and local.
#
# What this notebook implements:
# - **Strands Decider 2B** (`strands-decider-2B-hobson-v21`) on Apple Silicon — one forward
#   pass per member, no text generation
# - One **question battery** per member: `choice` (gut reaction), `noul` (would engage),
#   `score` (intensity)
# - A hand-written **10-member panel** (German developer audience — the flagship panel from
#   the doc, at toy scale)
# - **A/B delta map** between two wordings of the same announcement
#
# What it deliberately does NOT implement (see last cell): anchors, panel extraction,
# verbatim LLM voices, calibration. Outputs are **reaction maps, not behavior predictions**.

# %% [markdown]
# ## Setup — chart style and the decider engine

# %%
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap

from strands_decider.infer import load_engine
from strands_decider.schema import ChoiceQuestion, NoulQuestion, ScoreQuestion

# Validated reference palette (dataviz skill): categorical slot 1, diverging blue/red,
# sequential blue ramp, ink/grid roles.
PAL = dict(
    blue="#2a78d6",
    red="#e34948",
    ink="#0b0b0b",
    ink2="#52514e",
    muted="#898781",
    grid="#e1e0d9",
    baseline="#c3c2b7",
    surface="#fcfcfb",
)
SEQ_BLUE = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
cmap_seq = LinearSegmentedColormap.from_list("seq_blue", SEQ_BLUE)

_have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update(
    {
        "figure.facecolor": PAL["surface"],
        "axes.facecolor": PAL["surface"],
        "font.family": "sans-serif",
        "font.sans-serif": [f for f in ("Helvetica Neue", "Arial") if f in _have] + ["DejaVu Sans"],
        "text.color": PAL["ink"],
        "axes.edgecolor": PAL["baseline"],
        "axes.labelcolor": PAL["ink2"],
        "xtick.color": PAL["muted"],
        "ytick.color": PAL["muted"],
        "axes.grid": True,
        "grid.color": PAL["grid"],
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "figure.dpi": 110,
    }
)

MODEL_ID = "StrandsAgents/strands-decider-2B-hobson-v21"
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

t0 = time.time()
engine = load_engine(MODEL_ID, device=DEVICE)
print(f"engine loaded on {DEVICE} in {time.time() - t0:.1f}s")

# Warm-up pass (first call pays graph warm-up; keep it out of the panel timings).
t0 = time.time()
engine.ask(
    state="Warm-up.",
    questions={"ok": NoulQuestion(instructions="Ready?")},
)
print(f"warm-up battery in {time.time() - t0:.1f}s")

# %% [markdown]
# ## The panel — 10 members
#
# Hand-written persona cards in the shape the real product would extract from corpora:
# who they are, what they read, what sets them off. **Grounding grade: D** — this is a
# mental model typed by hand, not extracted from an owned corpus. In the real product
# these cards come with source snippets and anchor scores; here they are honest fictions.
#
# The audience: German developers reading a product announcement (the flagship panel
# from the design doc, scaled down to toy size).

# %%
PANEL = [
    {
        "name": "Marek",
        "archetype": "The Skeptic",
        "card": (
            "Senior backend engineer, 15 years in, Rust and Postgres at a logistics company. "
            "Has survived every hype cycle: SOA, microservices, blockchain, no-code. Default "
            "assumption: marketing lies until proven otherwise. Notices weasel words like "
            "AI-powered and revolutionary. Respects benchmarks, source code, and admissions "
            "of trade-offs. Comments mainly to debunk."
        ),
    },
    {
        "name": "Jonas",
        "archetype": "The Pragmatist",
        "card": (
            "Mid-career full-stack developer at a mid-size SaaS, TypeScript and Python. Ships "
            "features, evangelizes nothing. Picks boring technology his colleagues already know. "
            "Mild FOMO, no time to chase tools. Reads changelogs, not launch posts. Tries "
            "something new only if it kills a recurring chore."
        ),
    },
    {
        "name": "Elif",
        "archetype": "The Platform Builder",
        "card": (
            "Platform engineer who runs the CI and watches the cloud budget. Allergic to "
            "per-seat pricing that ignores usage. Cares about reliability, on-prem options, "
            "vendor lock-in, exit paths. Slow to trust a new vendor; reads the security page "
            "before the features page."
        ),
    },
    {
        "name": "Lena",
        "archetype": "The Student",
        "card": (
            "CS masters student writing a thesis on LLM evaluation. Genuinely excited by new "
            "models and papers; tries everything for a weekend and posts about it. Student "
            "budget: loves free tiers and academic licenses. Slightly allergic to enterprise "
            "sales language."
        ),
    },
    {
        "name": "Tobias",
        "archetype": "The Consultant",
        "card": (
            "Freelance consultant writing AI-transformation decks for Mittelstand clients. "
            "Lives on LinkedIn. Likes roadmaps, reference customers, and the phrase "
            "enterprise-ready. Wants something he can put on a slide without being laughed "
            "at. Unbothered by buzzwords; bothered by missing enterprise features."
        ),
    },
    {
        "name": "Ines",
        "archetype": "The Indie Hacker",
        "card": (
            "Solo founder, bootstrapped, ships small products for euro-denominated revenue. "
            "Hates subscriptions, especially per-seat. Loves one-time pricing, local-first "
            "tools, and no-telemetry defaults. Buys tools that compound; refuses tools that "
            "rent."
        ),
    },
    {
        "name": "Kwame",
        "archetype": "The OSS Maintainer",
        "card": (
            "Maintains a 4k-star data library on evenings and weekends. Deep suspicion of "
            "open-core: the useful part is always the paid part. Reads the LICENSE before "
            "the README. Watches whether free tiers are real or demos. Publicly calls out "
            "rug-pulls."
        ),
    },
    {
        "name": "Sandra",
        "archetype": "The Engineering Manager",
        "card": (
            "Engineering manager of two squads, 14 people. Meets anything new with: what does "
            "it cost, does it need a security review, does data leave the EU, who maintains "
            "it when the vendor disappears. Reads announcements risk-first. Wants the boring "
            "version with numbers in it."
        ),
    },
    {
        "name": "Dmitri",
        "archetype": "The Data Engineer",
        "card": (
            "Data engineer building pipelines. Hates AI-powered as a description of an LLM "
            "API call somewhere. Wants architecture diagrams and benchmark methodology. "
            " distrusts vendor-run evals. Comments rarely, but precisely."
        ),
    },
    {
        "name": "Chris",
        "archetype": "The Burned Out",
        "card": (
            "Nine years in, recently off a failed project, quietly job-hunting. Reads "
            "announcements with tired cynicism: another thing I will be asked to migrate to. "
            "Answers enthusiasm with sarcasm. Energy left for genuine time-savers; none for "
            "rebrands."
        ),
    },
]

pd.DataFrame(PANEL)[["name", "archetype"]]

# %% [markdown]
# ## The battery — one forward pass per member
#
# Each member's persona card + the stimulus becomes the **state**; the battery is three
# typed questions. The decider answers all three in a single forward pass, with a
# probability distribution over reactions — no text generation anywhere.

# %%
REACTIONS = ["excited", "supportive", "curious", "skeptical", "annoyed", "indifferent"]
INTENSITY_LEVELS = ["indifferent", "mild", "strong", "fired-up"]


def battery():
    """Fresh question set per member (one decider pass answers all of them)."""
    return {
        "reaction": ChoiceQuestion(
            instructions="What is this person's gut reaction to this post?",
            criteria={
                "excited": "wants to try it immediately, tells colleagues",
                "supportive": "positive but measured",
                "curious": "interested, will click and skim",
                "skeptical": "doubts the claims, wants evidence",
                "annoyed": "irritated, may reply critically",
                "indifferent": "scrolls past, no reaction",
            },
        ),
        "engage": NoulQuestion(
            instructions="Would this person reply to, comment on, quote, or share this post "
            "rather than just scroll past?"
        ),
        "intensity": ScoreQuestion(
            instructions="How strongly does this person feel about this post?",
            criteria=INTENSITY_LEVELS,
        ),
    }


def render_state(member: dict, stimulus: str) -> str:
    return (
        f"PERSONA: {member['card']}\n\n"
        f"You are this person, scrolling a developer news feed. You see this post:\n\n"
        f"---\n{stimulus}\n---\n\n"
        f"Answer as this person would, on gut reaction."
    )


def run_test(stimulus: str, panel: list = PANEL) -> pd.DataFrame:
    """Poll every panel member once; one decider pass per member."""
    rows = []
    t0 = time.time()
    for m in panel:
        t_ask = time.perf_counter()
        resp = engine.ask(state=render_state(m, stimulus), questions=battery())
        lat_ms = (time.perf_counter() - t_ask) * 1000
        a = resp.answers
        rows.append(
            {
                "member": m["name"],
                "archetype": m["archetype"],
                "reaction": a["reaction"].choice,
                **{f"p_{r}": round(a["reaction"].probabilities.get(r, 0.0), 3) for r in REACTIONS},
                "engage": round(a["engage"].noul, 2),
                "intensity": round(a["intensity"].score, 2),
                "confidence": round(a["reaction"].confidence, 2),
                "latency_ms": round(lat_ms),
            }
        )
    dt = time.time() - t0
    print(f"polled {len(panel)} members in {dt:.1f}s ({dt / len(panel) * 1000:.0f} ms/member)")
    return pd.DataFrame(rows)


# %% [markdown]
# ## The test — two wordings of the same message
#
# `STIMULUS_A` and `STIMULUS_B` are the two texts under comparison. Edit either one and
# re-run from here to re-poll the panel; every view below is comparative, so whatever
# the texts are, the delta map shows what moved between them.

# %%
STIMULUS_A = (
    "I feel that there is something we miss out as operations research community"
    " in context of the whole GenAI hype.\n\nIt is autoresearch loops. Sounds"
    " scary but it works really well! The idea is simple - hey, let’s give LLM"
    " direction of research, teach it ways to verify its own job and let’s check"
    " out the progress next day.\n\nI first tried it at work on a simple"
    " combinatorial optimization problem, which should be running super quick, so"
    " the tradeoff between quality of solution and speed was real. And to my"
    " surprise, it gave me quite creative solutions out of the box, which I would"
    " not have thought about myself and .. they were quite a bit faster than my"
    " baseline! \n\n26 full iterations, 24 hypotheses, 30 research ideas, in a"
    " single day, hands-off - and 6% improvement over quite a good baseline!"
    " Unfortunately out of my seeded ideas only of them made it (but one of the"
    " best one is built on my suggestion, so not everything is lost yet!)\n\nSo,"
    " I thought, let’s make it more available to others. To be honest, barrier to"
    " do it myself was a bit high - I had to think through couple of additional"
    " loop design decisions that original autoresearch loop by <Karpathy> did not"
    " need as it was applied to ML problem. Like infeasible solutions and grading"
    " objective and speed in the same score function. \n\nSo meet and greet my"
    " own operations research loop implementation, with a couple of custom design"
    " decisions! Good news, it should work largely out of the box and you can"
    " extend it to work for your optimization problems. Bad news it is currently"
    " compatible with Claude Code only, but hey, it is open for contributions!"
    " \n\nTry and give me your thoughts! Later, I will make a more detailed write"
    " up on how to do it from scratch (I am really excited by approach) and what"
    " I found important not to make an LLM to cheat! "
)

STIMULUS_B = (
    "The Operations Research community is sleeping on something massive in the"
    " GenAI wave: autoresearch loops.\n\nIt sounds like sci-fi, but it is an"
    " absolute game-changer. The concept is brilliantly simple: hand an LLM a"
    " research direction, teach it how to verify its own work, and check back in"
    " the morning to watch the magic unfold.\n\nI tested it out on a tough"
    " combinatorial optimization problem at work where speed and solution quality"
    " are in a constant tug-of-war. The results blew my mind. Out of the box, it"
    " started churning out wildly creative solutions I never would have dreamed"
    " up—and smashed past my baseline speed!\n\n⚡ 26 full iterations in a single,"
    " hands-off day\n\n💡 24 unique hypotheses and 30 research ideas tested"
    " autonomously\n\n🚀 A massive 6% improvement over an already stellar"
    " baseline\n\nSure, out of all my initial seeded ideas, only one made the cut"
    " (though it turned into one of the top performers, so I'm taking the"
    " win!).\n\nBuilding it wasn't a walk in the park, though. Andrej Karpathy’s"
    " original autoresearch loop was built for Machine Learning, meaning OR"
    " problems required a whole new playbook. I had to tackle unique hurdles like"
    " handling infeasible solutions and balancing grading objectives with speed"
    " in a single score function.\n\nTo share the wealth, I built my own"
    " operations research loop implementation packed with custom design"
    " decisions!\n\n✅ The Good News: It works largely out of the box and is fully"
    " customizable for your optimization problems.\n\n⚠️ The Bad News: It"
    " currently plays nice with Claude Code only—but it's open source and ready"
    " for contributions!\n\nDive in, give it a spin, and let me know what you"
    " think! I'm putting together a deep-dive write-up on how to build one from"
    " scratch—including the crucial safeguards you need to keep an LLM from"
    " cheating.\n\nLet's revolutionize how we optimize! "
)

df_a = run_test(STIMULUS_A)
df_b = run_test(STIMULUS_B)

cols = ["member", "archetype", "reaction", "engage", "intensity", "confidence"]
display(df_a[cols])
display(df_b[cols])

# %% [markdown]
# ## Reaction map — Stimulus A
#
# Two aggregates of the same measurement, and the gap between them matters:
#
# - **expected share** (bars) — the mean of every member's reaction probabilities. With
#   flat per-member distributions this is the honest aggregate.
# - **hardened counts** (printed below the chart) — each member collapsed to their single
#   top reaction.
#
# When confidence is low, hardened counts can look unanimous (10/10 the same reaction)
# while the expected shares stay spread — the unanimity is an artifact of the argmax,
# not a property of the panel. The heatmap below shows the full per-member surface.
# (Reaction map, not a behavior prediction; grade-D panel.)

# %%
probs = [f"p_{r}" for r in REACTIONS]
share_a = (df_a[probs].mean().set_axis(REACTIONS) * 100)

fig, ax = plt.subplots(figsize=(7.2, 2.9))
ax.bar(share_a.index, share_a.values, color=PAL["blue"], width=0.58,
       edgecolor=PAL["surface"], linewidth=1.5)
for i, v in enumerate(share_a.values):
    if v > 0.5:
        ax.annotate(f"{v:.0f}%", (i, v), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=10, fontweight="bold", color=PAL["ink"])
ax.set_title("Reaction distribution — Stimulus A (expected share of panel)")
ax.set_ylabel("expected share (%)")
ax.set_ylim(0, max(10, share_a.max() + 7))
ax.tick_params(axis="x", labelsize=9.5)
plt.show()

print("hardened top-reaction counts:", df_a["reaction"].value_counts().to_dict())
print(f"mean choice confidence: {df_a.confidence.mean():.0%}")

# %%
fig, ax = plt.subplots(figsize=(7.2, 4.8))
mat = df_a[[f"p_{r}" for r in REACTIONS]].to_numpy()
im = ax.imshow(mat, cmap=cmap_seq, vmin=0, vmax=1, aspect="auto")
ax.set_xticks(range(len(REACTIONS)), REACTIONS, fontsize=9.5)
ax.set_yticks(range(len(df_a)), [f"{m} — {a}" for m, a in zip(df_a.member, df_a.archetype)],
              fontsize=9)
for i in range(mat.shape[0]):
    for j in range(mat.shape[1]):
        v = mat[i, j]
        ax.annotate(f"{v:.2f}", (j, i), ha="center", va="center", fontsize=8,
                    color="#ffffff" if v > 0.6 else PAL["ink"])
ax.grid(False)
cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
cbar.set_label("P(reaction)", fontsize=9, color=PAL["ink2"])
cbar.outline.set_visible(False)
ax.set_title("Per-member reaction probabilities — Stimulus A")
plt.show()

# %% [markdown]
# ## The A/B delta map — what moved when the wording changed
#
# Deltas of **expected share** (probability mass, percentage points), so a wording change
# that shifts each member's distribution — without flipping anyone's top reaction — still
# shows up here. Blue = gained share going from A to B, red = lost share. n=10 means
# these deltas are directional, not significant — at the real panel size (500–2,000)
# the same chart is the product's core view.

# %%
delta_share = (df_b[probs].mean() - df_a[probs].mean()).set_axis(REACTIONS) * 100
delta_engage = (df_b["engage"].mean() - df_a["engage"].mean()) * 100
delta_intensity = df_b["intensity"].mean() - df_a["intensity"].mean()

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.1), width_ratios=[3, 1])
colors = [PAL["blue"] if d > 0 else PAL["red"] if d < 0 else PAL["muted"] for d in delta_share]
ax1.bar(delta_share.index, delta_share.values, color=colors, width=0.58,
        edgecolor=PAL["surface"], linewidth=1.5)
for i, v in enumerate(delta_share.values):
    if v != 0:
        ax1.annotate(f"{v:+.0f}", (i, v), xytext=(0, 3 if v > 0 else -11),
                     textcoords="offset points", ha="center", fontsize=9,
                     fontweight="bold", color=PAL["ink"])
ax1.axhline(0, color=PAL["baseline"], linewidth=1)
ax1.set_title("Change in reaction share, B vs A (pp)")
span = max(10, np.ceil(max(abs(delta_share.values)) / 10) * 10 + 10)
ax1.set_ylim(-span, span)
ax1.tick_params(axis="x", labelsize=9)

ax2.bar([0], [delta_engage], color=PAL["blue"] if delta_engage > 0 else PAL["red"],
        width=0.45, edgecolor=PAL["surface"], linewidth=1.5)
ax2.annotate(f"{delta_engage:+.0f} pp", (0, delta_engage),
             xytext=(0, 3 if delta_engage > 0 else -11), textcoords="offset points",
             ha="center", fontsize=9, fontweight="bold", color=PAL["ink"])
ax2.axhline(0, color=PAL["baseline"], linewidth=1)
ax2.set_title("Would-engage")
ax2.set_xticks([])
ax2.set_xlim(-0.6, 0.6)
ax2.set_ylim(min(0, delta_engage) - 6, max(0, delta_engage) + 8)
fig.tight_layout()
plt.show()

print(f"mean intensity: A={df_a.intensity.mean():.2f}  B={df_b.intensity.mean():.2f} "
      f"({delta_intensity:+.2f} on 0–3 scale)")

# %% [markdown]
# ## Extremes — the members worth listening to
#
# The real product gives the ~8 most informative members an LLM voice (the theater).
# Here we keep only the measurement: the highest-intensity members and their full
# reaction distributions.

# %%
for _, row in df_a.sort_values("intensity", ascending=False).head(3).iterrows():
    top2 = sorted(REACTIONS, key=lambda r: row[f"p_{r}"], reverse=True)[:2]
    print(
        f"{row.member} ({row.archetype}) — intensity {row.intensity}/3, "
        f"engage {row.engage:.0%}, confidence {row.confidence:.0%}\n"
        f"  top reactions: " + ", ".join(f"{r} {row[f'p_{r}']:.0%}" for r in top2)
    )

# %% [markdown]
# ## Timing — how long inference takes
#
# Two regimes, both as sequential single-member calls on this Mac (no batching, reference
# conv kernel — the optimized `causal_conv1d` is not available on macOS):
#
# - **first poll, new stimulus**: every member state is new
# - **re-poll, same stimulus**: the live re-poll gesture
#
# One honest finding from the numbers below: re-polling is **not** faster. The engine's
# prefix cache works *within* one `ask` (the state is encoded once and its KV cache
# broadcast across the three questions) — there is no cross-call state cache. So the
# prototype's re-poll latency equals first-poll latency, and the product's 1–3 s
# interactive tier at 200–500 members must come from **batching many members into one
# forward pass**, not from caching.

# %%
NOVEL_STIMULI = [
    "Our coding platform now runs fully offline; nothing leaves your machine.",
    "New release: completions are 2x faster, same price, no new subscription tier.",
    "We are raising the team plan price by 10% in January. Existing plans keep their "
    "rate for 12 months.",
]


def poll_latencies(stimulus: str, rounds: int = 1) -> np.ndarray:
    """Per-member engine.ask latency in ms, over `rounds` passes of the panel."""
    lats = []
    for _ in range(rounds):
        for m in PANEL:
            t0 = time.perf_counter()
            engine.ask(state=render_state(m, stimulus), questions=battery())
            lats.append((time.perf_counter() - t0) * 1000)
    return np.array(lats)


first = np.concatenate([poll_latencies(s) for s in NOVEL_STIMULI])  # 30 first-touch calls
repoll = poll_latencies(STIMULUS_A, rounds=3)  # same states, polled again


def latency_row(a):
    return {
        "mean (ms)": a.mean(),
        "p50 (ms)": np.percentile(a, 50),
        "p95 (ms)": np.percentile(a, 95),
        "max (ms)": a.max(),
    }


timing_df = pd.DataFrame(
    {
        "first poll (new stimulus)": latency_row(first),
        "re-poll (same stimulus)": latency_row(repoll),
    }
).T.round(0)
display(timing_df)

scale_df = pd.DataFrame(
    {
        "sequential poll estimate": {
            f"{n} members": f"{first.mean() * n / 60000:.1f} min at {first.mean():.0f} ms/member"
            for n in (500, 1000, 2000)
        }
    }
)
display(scale_df)
print(f"one 10-member poll: {first[:10].sum() / 1000:.1f}s first / {repoll[:10].sum() / 1000:.1f}s re-poll")

# %% [markdown]
# ## Optional: live re-poll
#
# The product's core gesture — edit the wording, watch the distribution move. Works when
# the notebook runs interactively: edit the text, press the button, the panel re-polls in
# a few seconds. (In the static, executed copy of this notebook the widget renders but
# nothing is clickable.)

# %%
try:
    import ipywidgets as W
    from IPython.display import clear_output, display

    box = W.Textarea(value=STIMULUS_A, layout=W.Layout(width="100%", height="90px"))
    button = W.Button(description="Re-poll panel", button_style="primary")
    out = W.Output()

    def on_click(_):
        with out:
            clear_output(wait=True)
            df = run_test(box.value)
            counts = df["reaction"].value_counts().reindex(REACTIONS, fill_value=0)
            fig, ax = plt.subplots(figsize=(7.2, 2.6))
            ax.bar(counts.index, counts.values, color=PAL["blue"], width=0.58,
                   edgecolor=PAL["surface"], linewidth=1.5)
            for i, v in enumerate(counts.values):
                if v > 0:
                    ax.annotate(str(v), (i, v), xytext=(0, 3), textcoords="offset points",
                                ha="center", fontsize=10, fontweight="bold", color=PAL["ink"])
            ax.set_title("Live reaction distribution")
            plt.show()
            display(df[cols])

    button.on_click(on_click)
    display(W.VBox([box, button, out]))
except ImportError:
    print("ipywidgets not available — edit STIMULUS_A/STIMULUS_B and re-run the cells above.")

# %% [markdown]
# ## What this prototype does not do (yet)
#
# Per the design doc, the missing layers are the ones that make a panel *trustworthy*
# rather than just fast:
#
# - **Anchors** — no (stimulus → known reaction) pairs, no Brier scoring, no breakage
#   warnings when a persona is edited. This panel cannot be wrong in a detectable way yet.
# - **Grounding** — grade-D personas typed by hand; no corpus extraction, no source
#   snippets, no reweighting to marginals.
# - **Verbatims** — no LLM speaks for extreme members.
# - **Scale** — 10 members; the cost model says 500–2,000 is the real tier and still
#   seconds-fast locally.
#
# Next steps if this feels right: anchor harness first (it is the honesty mechanism),
# then the paste-20-messages panel builder, then scale to 500.
