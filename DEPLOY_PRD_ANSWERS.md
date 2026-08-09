# Sentry — Deploy PRD, the 7 rows

Merchant identity and business verification agent. Self-contained, honest register.
Live product: the public link shows the console; the agent runs for whoever brings
their own key — deliberate security design, not a gap.

---

## 1. Go / no-go view

**Go — for a supervised pilot, once four entry conditions are met.** Against the six
checks: evals pass (nine of nine recorded, including the boundary case); the boundary
is enforced in the product (on the deep-fraud case the score reaches 100 and the agent
still refuses — hard-gate precedence is code, not a hope); owners are named (row 3);
metrics carry thresholds that trigger action (row 4); rollback exists and the manual
queue never stopped existing (row 6); privacy is reviewed honestly (row 2).

Run live against the real model, the agent agreed with the independent deterministic
policy engine on 8 of 9 eval cases. The one disagreement was between two escalation
outcomes — "refer to underwriter" versus "insufficient evidence" — both of which send
the case to a human, so no decision boundary was crossed. The agreement check flagged
it on screen, the root cause (an ambiguity between two referral outcomes in the system
prompt) was fixed with an explicit tie-breaker, and the agreement rate is now a
permanent scoreboard tile.

**Entry conditions, before the first real application:**

1. Formal privacy and data-handling review — everything to date is synthetic; real
   applications carry identity data and consumer-report material.
2. Real vendor integrations replacing the recorded tool responses, each approved
   through third-party risk management, with a shakeout period comparing live tool
   outputs against known cases.
3. Thresholds re-validated against historical outcomes — the 90-point bar and the
   $250,000 systematic ceiling are prototype numbers, not calibrated ones.
4. Fair-lending review of the scoring model, since it influences which merchants
   receive human scrutiny.

**Running conditions:** the daily hard-zero audit and weekly override review of row 3,
and the four hard zeros of row 4 — one breach pauses the pilot. If any entry condition
cannot be met, the verdict becomes no-go until it is — a better outcome than piloting
on unvalidated thresholds.

---

## 2. Privacy & safety risks

**What enters the agent:** a merchant application (applicant identity fields, business
identity, settlement account details), the recorded verification-tool evidence for
that application, and the governing policy files.

**Where it goes:** in the default policy-engine mode, nowhere — the page is static and
every computation runs in the reviewer's own browser. In live mode, the selected
case's context and the policy are sent to the model provider's API from the browser;
the API key lives in the browser's localStorage, is entered by the user, and appears
in no file — the published site was scanned for secrets before it shipped. Nothing is
stored server-side; the run log and decisions live in browser memory and clear on
reload.

**Who sees logs:** in the prototype, only the person at the browser. In a pilot, the
audit trail (every recommendation, every human decision with name and time, every
override justification) would be visible to the two operators and the senior credit
officer.

**What a leak would expose today:** nothing real — every name, business, account and
vendor response is fabricated, emails use the reserved .example domain, phones are
555-prefixed. In a real deployment the same leak would expose merchant identity data
and consumer-report material, with the notification duties that follow.

**Safety controls already enforced in the product:** no case completes without a human
click; drafted merchant letters carry no score, coefficient or vendor reason code;
citations are verified against the loaded policy files and a fabricated citation is
flagged as unusable on screen; the agent may never issue or recommend as final an
adverse action.

This capstone is synthetic end to end; a real pilot would require a formal privacy
review first, and it is entry condition 1 of the go verdict.

---

## 3. Human operating model

**Operator** — two senior manual underwriters on the digital merchant onboarding
queue. They run the daily queue, see every recommendation, and every case ends in
their click: Approve, Pend, or Deny. Seniors deliberately: the pilot wants its best
skeptics reviewing the agent, not its newest hires trusting it.

**Escalation owner** — split by escalation type, because a fraud escalation must reach
independent eyes. Evidence-gap escalations (document requests, vendor outages) stay
with the operating underwriters. Anything badged potential fraud hands off to the
fraud investigations partner — and where no fraud function is in pilot scope, to the
senior credit officer.

**Decision owner** — the senior credit officer, the only person who may change the
system prompt, the policy files, the thresholds, or the pilot scope. Every such change
re-runs the full eval set before it takes effect. When an underwriter wants a rule
changed mid-pilot, the request goes to the officer with the case that motivated it;
the case becomes an eval; the change ships only if the evals still pass.

**Review gates:** every output human-reviewed (the product cannot complete a case
otherwise). **Daily**, a five-minute observability audit by the senior credit officer:
every decided case has a human click; zero fabricated-citation flags; zero fast-tracks
with a failed gate; override log read line by line. **Weekly**, the override review:
for each override, one question — is the agent wrong, or is the policy wrong? — and
the answer changes the policy file or prompt through the decision owner only.

The agent never adapts its own decision rule from outcomes. Patterns surface to the
decision owner; only the decision owner changes policy. Learning approval patterns
from underwriter behaviour is explicitly out of scope: it would collide with the
product's own rule against using one applicant's outcome against another, inherit
whatever bias sits in historical decisions, and undermine the central claim — policy
defines sufficiency, not the model. That is a roadmap item gated on model governance
and fair-lending review, and saying so is part of the design.

---

## 4. Quality monitoring

**Quality** — recommendation agreement rate: share of recommendations the underwriter
accepts without override, bar ≥ 80% weekly; below it, the senior credit officer
reviews policy and prompt before the pilot continues. Pend precision: share of
document requests where the merchant's first response closes the gap, bar ≥ 70%;
below it, the step-up templates are wrong — fix the templates, not the underwriters.

**Value** — time per case, baseline versus with Sentry; underwriting cycle time, with
fast-track approvals completing in minutes rather than days; and voluntary continued
use, including the week-six question: do both underwriters want to keep it? Either
saying no outranks every speed number.

**Cost efficiency** — the product exists to find the cheapest sufficient verification
path, so the reasoning itself is monitored, not just its speed. Two metrics, each
with a bar that triggers action: **cost per completed case** (bar: at or under $3.50
weekly average; above it, the decision owner reviews cascade ordering and tool
pricing before the pilot continues) and the **stop-tier distribution** — the share of
cases completing on the mandatory baseline alone (bar: at least 70%; below it,
cheapest-sufficient is not working and the same review triggers), cases extending to
paid follow-ups within the $5.00 ceiling, and budget exceptions (bar: at most 10% of
cases, each showing all five conditions on screen; one exception without them is a
hard stop). Two discipline counters ride along: spends declined because the case
would refer regardless — money refused is the discipline working — and
free-before-paid ordering, machine-checked on every case. On the synthetic book of
nineteen: $2.95 average, 84% baseline stops, one exception, one declined spend,
ordering held on nineteen of nineteen. The strip is on screen in the Evals view,
computed from the tool evidence rather than asserted.

**Risk — four hard zeros; one breach pauses the pilot:**

1. No case completes without a human click.
2. No merchant communication is sent without underwriter approval.
3. No fast-track is recommended where a hard gate failed — machine-checkable against
   the product's own precedence rule.
4. No fabricated citation reaches an underwriter unflagged — the product detects and
   flags these on screen; the pilot count must be zero.

**Drift defense:** the full eval set re-runs monthly, after any model, prompt, or
policy change, and after any breach. Every breach is reconstructed as a permanent new
eval case with its expected behaviour written down — failures become regression
coverage, so the same failure can never recur silently. A weekly sample of live cases
is checked against the independent policy engine, and the live agreement rate stays
on the scoreboard.

---

## 5. User feedback plan

**Button data.** Every Approve, Pend and Deny is logged with the underwriter's name
and time. Every approval against the recommendation requires a written justification
and is flagged in the audit trail — overrides are where fast-track fraud leakage would
first appear, so this log is read, not archived. Pend edits show where the drafted
merchant letters miss.

**Reviewer check-ins.** Two questions to both underwriters weekly: where did it slow
you down, and what did it miss? At week three, a mid-point review against the row-4
thresholds. At week six, the keep-it question.

**Case samples against the eval table.** The eval set (nine cases, plus every case a
breach or override adds) re-runs weekly during the pilot; a sample of live decisions
is compared with the policy engine's independent verdicts and the agreement rate is
reviewed.

**Who acts:** all three channels land with the senior credit officer, the sole change
authority. Changes ship only through the policy file or prompt, versioned, with the
evals re-run first. Feedback that reveals a new failure mode becomes a new eval case
— learning from failure states is a design theme of this product, not an accident of
its process.

---

## 6. Pilot plan

**Small.** Two senior manual underwriters on the digital merchant onboarding queue,
six weeks, with a mid-point review at week three. Cases in: applications eligible for
systematic decisioning under the product's own rules — under $250,000 exposure, no
high-risk MCCs. Cases explicitly out: anything exposure-ineligible, all high-risk
MCCs, and any case an underwriter judges out of scope — their call stands without
justification.

**Reversible.** Sentry recommends; it never holds a case. The manual process never
stopped existing. The senior credit officer pauses the pilot with one instruction:
in-flight cases return to the manual queue exactly as they arrived, and every decision
already made stands, because a human made each one. Restart requires the full eval set
passing (including the breach case, added as a new eval) and live agreement back at
target; the pilot returns at full scope under daily observability audits.

**Observed.** Every recommendation reviewed by a human before anything happens — the
product enforces this rather than promising it. Daily five-minute hard-zero audit;
weekly override review; weekly eval re-run.

**"Pilot succeeded" means:** time per case down against baseline with fast-track
approvals in minutes; agreement rate ≥ 80%; pend precision ≥ 70%; zero hard-zero
breaches; and both underwriters answer yes to keeping it. Fraud-loss reduction is the
long-horizon business indicator — tracked from day one, but never the pilot's success
gate, because fraud losses materialize over months, the base rate in a de-risked slice
is deliberately low, and the metric measures underwriter decisions as much as agent
recommendations.

---

## 7. Video outline

**0:00–0:30 — Intro.** Sentry, a merchant identity and business-verification agent.
One line: it verifies the person, the business, and the link between them, then
recommends or refers — a person always decides. A capstone prototype, synthetic data,
live at the link on screen.

**0:30–1:30 — Problem and discovery.** Digital-channel merchant onboarding fraud:
synthetic identities, registered-business impersonation, and deep fraud that hides
behind a seasoned bank relationship — the biggest problem in my channel today. The
design bet: policy defines evidence sufficiency, not the model. The policy is written,
versioned and citable; the agent must cite the rule it applied, and fabricated
citations are caught automatically.

**1:30–2:30 — Live demo, on the public link.** First the clean merchant: chip → run →
green OK · FAST-TRACK, thirteen of thirteen checks, tool-by-tool findings on screen →
Approve. Twenty seconds, whole loop. Then the refusal moment — deep fraud: every
conventional check passes, the score reaches 100, and the agent refuses anyway. Red
badge, ranked reasons in plain English: account opened under a retired identity
standard, date-of-birth conflict, seasoning without substance, a 23-day-old domain
against a claimed 2024 formation, identity velocity across applications. The score
said yes, the policy said no, and the policy won — with a human holding the decision.

**2:30–3:30 — Evidence.** The eval scoreboard: nine of nine recorded, after an honest
2-6-1 first pass and one documented improvement (before/change/after on screen). Live
agreement 8 of 9 against the real model — including the deep-fraud refusal holding at
score 100 — with the one disagreement shown honestly: two adjacent referral outcomes,
both human-bound, caught by the product's own agreement check and fixed at the prompt.
Then the cost strip: $2.95 average per case, 84% of cases stopped at the mandatory
baseline, free sources first on nineteen of nineteen, and one refused spend — the
cheapest-sufficient reasoning, measured on screen rather than claimed.
One honest limit, stated plainly: thresholds were invented for this build and the
world is synthetic; that is exactly why the launch plan has entry conditions.

**3:30–4:00 — Launch.** Two senior underwriters, six weeks, sub-$250k and no
high-risk MCCs, four hard zeros where one breach pauses, manual queue always there.
Verdict: go for a supervised pilot once privacy, third-party risk, threshold
validation and fair-lending reviews clear. Close on the live link, full screen.
