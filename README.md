# Sentry — merchant identity & business verification agent

**[Open the live demo →](https://medotokata.github.io/sentry-merchant-verification/)**
No install, no key needed to explore. Synthetic data throughout.

Digital merchant onboarding pays for fraud twice: once in losses, and again in the
manual scrutiny every clean application inherits. Sentry separates the two — it
fast-tracks what is demonstrably clean and, for everything else, does the evidence
work so a human starts at judgement instead of gathering.

The architectural bet, stated once because everything below follows from it:

> **The decision rule is deterministic. The evidence gathering is agentic.**
> A written 175-rule policy defines what evidence is *sufficient*. The agent decides
> which of 28 verification tools to call, in what order, and when to stop.

Most builds do the reverse — model judges risk, checks are hard-coded. In a regulated
decision that is backwards: a model that decides sufficiency cannot be audited, and
unauditable is unusable. Inverting it is what makes the signature behaviour possible —
on the deep-fraud case every conventional check passes and the confidence score reaches
**100**, and the agent still refuses, because relationship-provenance rules outrank the
score and the rule that caught it is readable, versioned, and cited on screen.

---

## What is measured

Deterministic engine over the 19-application synthetic book:

| | |
|---|---|
| Outcomes | 11 fast-track · 7 referred · 1 manual routing · 0 errors |
| Avg verification cost | **$2.95** per completed case |
| Stop discipline | **84%** resolve on the mandatory baseline; 1 budget exception |
| Ordering | free public sources before paid on **19/19** (machine-checked) |
| Eval suite | 9 cases recorded, expected-vs-actual, human-judged |
| Agent ↔ policy agreement | **8/9** live against `claude-opus-5` |

The one live disagreement was between two escalation outcomes that both route to a
human — no decision boundary crossed. It was caught by the product's own agreement
check, root-caused to an ambiguity in the prompt, and fixed with an explicit
tie-breaker. That trail is in [`docs/02-deploy-prd.md`](docs/02-deploy-prd.md).

---

## Technical concepts

**Agentic tool orchestration under a cost bound.** The core loop is not classification,
it is sequential action selection: observe evidence → choose the next tool → re-evaluate
→ stop. Stopping is the product. A rules engine runs everything (slow, expensive); a
human runs checks by intuition (inconsistent). The cascade exhausts free public sources
(GLEIF, RDAP, FDIC) before any paid vendor call, and buys a paid check only when it is
*decisive* — affordability is explicitly not a justification. One rule permits a single
over-budget call when five conditions all hold; another **forbids** spending when the
case refers regardless of the result. Both are enforced and both are counted.

**Policy-as-code with machine-verifiable citations.** Two markdown policy files carry
175 indexed rule IDs. They are embedded into the artifact at build time and shipped in
the model's system prompt. Every output must cite the rule IDs it relied on; each cited
ID is resolved against the loaded policy text at render time, and an unresolvable
citation is flagged on screen as a fabrication. Hallucinated grounding fails loudly
instead of passing quietly.

**Dual-run verification (the differential oracle).** The deterministic policy engine and
the LLM agent run independently on identical evidence, and the UI diffs them. The engine
alone proves the *policy*; only the live agent proves the *agent*. The agreement rate is
a first-class metric, not a footnote — it is the number that separates a validated policy
from a validated model.

**Hard-gate precedence over scoring.** Gates are evaluated before the score is read. A
gate passes only on an explicit `Success`; everything else is a fail or a gap, and the
two are kept distinct internally because that distinction routes a case to fraud review
versus a document request. A high score can never override a failed gate — which is
exactly the property the score-100 refusal demonstrates.

**Structured generation with defensive parsing.** The agent returns 15 labelled fields.
The parser is total: malformed output surfaces the raw text with an explicit
"did not match format" notice rather than crashing or silently half-rendering.

**Deterministic build with a smoke gate.** `build/build_index.py` is the single source of
truth. It reads `data/*` and `policies/*`, embeds them as JS constants, and emits
`index.html`. The build fails if any of ~100 required functions is missing, and reports
intentional redefinitions. Never hand-edit the artifact.

**Zero-dependency single-file runtime.** One HTML file: no framework, no bundler, no CDN,
no server. Double-click to run, or serve statically. That constraint is a feature — the
whole system is auditable in one file and deploys anywhere.

**Credential hygiene by design.** The API key lives only in the visitor's
`localStorage`, entered in-app, and appears in no file — the repo was scanned for secrets
before it ever went public. The published link therefore shows the product to everyone
and runs the model only for someone who brings their own key.

**Eval harness with human-held verdicts.** Nine cases with expected behaviour, actual
outcomes computed from the run, and Pass / Needs-work / Fail judged by a person — the
agent never grades itself. Verdicts persist to `localStorage`, with the recorded set
shipped in the artifact so evidence travels with the file.

**Built with:** vanilla JS · Python 3 build step · Anthropic Messages API
(`claude-opus-5`) with prompt caching · Markdown policy corpus · CSV/JSON fixtures ·
GitHub Pages.

---

## Repository layout

```
index.html            the entire runtime - generated, never hand-edited
build/
  build_index.py      source of truth: embeds data + policy, emits index.html
data/
  synthetic_merchants.csv    19 applications
  mock_tool_responses.json   344 tool records, 28 distinct tools
  application_events.jsonl   ordered field-entry events
  eval_cases.csv             9 evals with expected behaviour
  eval_verdicts.csv          recorded human verdicts
policies/
  verification_policy_v1.md  175 indexed rules - the decision authority
  step_up_policy_v1.md       approved merchant-request templates
docs/
  01-develop-prd.md   product spec: scope, data, evals, improvement, limits
  02-deploy-prd.md    launch plan: pilot, owners, monitoring, go/no-go
  decision-log.md     build log - decisions, reversals, defects found and fixed
```

Rebuild:

```bash
cd build && python3 build_index.py
```

---

## Agent portfolio

Sentry is the first agent in this portfolio. The pattern it establishes is meant to be
reused: **deterministic policy for the decision, an agent for the path to it, a human on
the terminal action, and a differential check between the two.** Subsequent agents live
under `agents/<name>/` with their own `index.html`, data, and policy corpus, and are
listed here as they ship.

| Agent | Domain | Status |
|---|---|---|
| **Sentry** | Merchant identity & business verification | Live |

---

## Honest limits

A prototype, not a control. Thresholds and coefficients were authored for this build and
validated against no real outcomes. Vendor responses are recorded fixtures; only GLEIF,
RDAP and FDIC are genuinely live sources. Fair-lending and adverse-action handling is
illustrative — it shows where those duties attach and implements none of them. There is
no model governance, no retention policy, and no access control. Every name, business,
account and vendor response is fabricated; emails use the reserved `.example` domain.
A real pilot would require privacy, third-party-risk, threshold-validation and
fair-lending reviews first — enumerated as entry conditions in
[`docs/02-deploy-prd.md`](docs/02-deploy-prd.md).
