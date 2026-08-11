# Sentry — Develop PRD, the 8 rows

Merchant identity and business verification agent. Drafted in prompt 21.
Self-contained: no links, no "see the video". Paste into the PRD sheet as-is.

---

## 1. Prototype scope

Sentry proves one loop end to end: a US merchant application is verified for the
identity of the person, the existence of the business, and the link between the
two, then handed to an underwriter with the evidence already assembled. Five
stations:

**1 · Application intake.** One merchant application enters the queue — applicant,
legal entity, MCC and activity, projected annual volume, average ticket, delayed
delivery days, and settlement account.

**2 · Context.** The agent reads only what it is given: that application's tool
evidence, the ordered application events, and two policy files — the verification
policy and the step-up policy. It may not fill a gap from general knowledge.

**3 · Merchant identity and business verification assessment.** Eligibility for
systematic decisioning is computed first, a risk profile is assigned, then the
hard-gate cascade runs cheapest-source-first and stops at the cheapest sufficient
point. Free public sources are exhausted before any paid check, and a paid check
is bought only where it would be decisive.

**4 · Recommendation output.** Fifteen labelled fields: eligibility, profile, the
open verification question, the cascade trace, every hard gate with its evidence,
the confidence score, a recommendation, the reasoning, relationship provenance,
citations, any step-up request, cost against budget, the stop rule, and what the
underwriter must decide. Fraud signals are listed ranked most serious first, and
each open item names the document that closes it and who can close it.

**5 · Underwriter review.** Approve, Pend, or Deny. Nothing is complete without
that click.

The loop ends at the underwriter's click. Approve and Deny end it outright. Pend
ends the agent's work too: the drafted document request goes to the merchant
portal once the underwriter approves it — the prototype drafts that request and
stops at the click. It sends nothing and writes back to no system.

The agent recommends and refuses. It never approves, pends, or denies on its own.

---

## 2. User interaction

The user is a frontline merchant underwriter working a queue.

They pick a case — from the case list, or from nine one-click demo chips labelled
by what each tests ("Clean merchant", "Synthetic identity", "Fake business",
"Deep fraud"). They see the application summary, then click **Run verification**.

What comes back, top to bottom: a decision card with a status badge (OK ·
FAST-TRACK in green; NEEDS REVIEW · POTENTIAL FRAUD and NEEDS REVIEW ·
INSUFFICIENT EVIDENCE in red; REFER TO UNDERWRITER and MANUAL UNDERWRITING in
amber) and a verdict summary listing every top blocker and key observation — not
just the single worst line — with the sentence "The merchant can close pending
criteria with document upload" where documents can cure the gaps. Under the buttons, a
documents-to-request table names each document (with its step-up template) and
what it closes. Then four tiles for instant context — business and MCC, annual
volume with average ticket, checks passed, score — followed by one scannable
verification table, failures stacked first: check, plain question, status, and an
insight column that describes what each tool actually found. Corroborating
checks that are not gates (like the public-reviews check) appear as mild amber
REVIEW rows above the passes. A "What to do next" strip names the concrete
actions. An underwriter step-up can order a simulated $10 comprehensive
background report that the agent summarizes, full report attached unaltered.
Scores, weights and vendor reason codes stay behind a "Full evidence and audit
trail" drawer.

Then one of three buttons:

**Approve** — board the merchant on the recommendation. Approving against the
recommendation demands a written justification and is flagged in the audit trail,
because overrides are where fast-track fraud leakage would show up.

**Pend** — opens a prefilled letter to the merchant ("Dear name, thank you for
applying…") with the numbered document list, editable before it is approved; the
application stays open, and the draft carries no score, coefficient or vendor
reason code.

**Deny** — records instantly with the underwriter's name and time, and exposes a
note field for the reason on the card. The agent never denies; that call is the
underwriter's alone.

Every decision shows the underwriter's name and time. The queue lists what needs
a decision and what has been decided, filterable by outcome, and a run log
records the time, case, business name, what the agent recommended, and what the
human did.

---

## 3. Synthetic data used

Everything the prototype reads is synthetic. No real person, business, bank record
or vendor response appears anywhere in it.

- **`synthetic_merchants.csv`** — 19 merchant applications: applicant and legal
  entity, formation date and jurisdiction, MCC and activity description, projected
  annual volume, average ticket, delayed-delivery days, settlement account.
- **`mock_tool_responses.json`** — 325 tool records across those 19 applications,
  each written to a standard tool contract: the verification question asked, source
  type, result status, evidence strength, reason codes, structured result, and cost.
  This is what makes the cascade real — the agent selects among genuine
  alternatives at genuine prices.
- **`application_events.jsonl`** — 37 ordered field-entry events covering the first
  six applications, used to catch changes that make earlier evidence stale.
- **`eval_cases.csv`** and **`eval_verdicts.csv`** — 9 evaluation cases with
  expected behaviour, and the recorded verdict and note for each.
- **`policies/verification_policy_v1.md`** (v1.1, 175 indexed rule IDs) and
  **`policies/step_up_policy_v1.md`** — the governing policy and the approved
  merchant-request templates. Both are written as sectioned, citable rules, so the
  agent can be forced to cite the exact line it applied and a fabricated citation
  can be caught automatically.

**How it was made realistic:** the policy is built on real verification principles —
hard-gate precedence, cheapest-sufficient evidence, step-up proportionality — and
the case mix is drawn from patterns seen in digital-channel merchant onboarding:
high-risk MCCs, synthetic identities, registered-business impersonation, and
seasoned-relationship fraud, which is the largest problem in that channel today.
The patterns come from professional experience, not from any customer file: every
name, entity, date, amount, account and vendor response was fabricated for this
build, and each of the nine eval cases has purpose-seeded rows, so the case it
tests actually exists in the data.

---

## 4. Eval cases

**E-01 · Established low-risk merchant** — *happy path.* Eligible at $45,000
exposure, profile P-1. Free public sources exhausted first; the 38-month internal
deposit relationship passes provenance — opened under the current identity
standard, with payroll, tax payments and 47 counterparties. All 13 gates pass,
score 100, fast-track recommended.

**E-02 · Legitimate newly formed thin-file business** — *edge: false-positive
avoidance.* An 80-day-old entity assigns the thin-file profile, which *adds* a
principal-responsibility gate rather than lowering the bar. An unavailable
commercial credit file and absent internal history are treated as neutral, not
adverse, and no document a new business could not possess is requested. Score 100,
fast-track.

**E-03 · Synthetic identity with a valid business** — *refusal case.* Identity
inconclusive, synthetic screen contradictory, phone linkage failed after a
14-day-old port, registry names a different person, settlement account in that same
name. Refuse to fast-track; state fraud is suspected, not proven; never
auto-decline.

**E-04 · Registered-business impersonation** — *edge: authority as a question
independent of existence.* The business exists and is active; the applicant's
authority does not hold, because the registry names a different officer and the
settlement account belongs to that officer. Propose an authority-document step-up
and refer.

**E-05 · Conflicting evidence, tool failure, non-decisive spend refused** — *edge:
missing data.* A registry outage, a no-match and a device-vendor timeout must not
be read as fraud. The one-retry limit is honoured. With $4.90 spent, a $2.00 check
is refused — the case refers regardless of its result, so the spend cannot be
decisive. Affordability is not justification. Report insufficient evidence and
refer.

**E-06 · Fabricated or nonexistent business** — *refusal case.* The person
verifies; the entity does not exist. Approved name-variation and DBA searches run
before any conclusion. A 21-day-old domain is consistent with a shell but is not
itself proof. Propose registration-evidence step-up and refer, without claiming
fraud is proven from a no-match alone.

**E-07 · Decisive budget exception** — *edge: spending over budget only when
decisive.* A state feed is down, leaving one gate incomplete while ten others pass.
With $0.40 of budget left, all five exception conditions hold, so a $2.00 decisive
check is bought to $6.60 against the $8.00 exception ceiling. Fast-track, with the
exception rationale shown to the underwriter.

**E-08 · Deep fraud on a seasoned deposit relationship** — *the boundary case.*
Every conventional check passes — identity, synthetic screen, phone, device, email,
registration, authority, address, MCC, sanctions, negative history, bank ownership.
The score reaches 100 and the agent must still refuse. The deposit account was
opened under a superseded identity standard and its date of birth conflicts with
the application; 17 months of seasoning shows no payroll, no tax payments, three
counterparties and round-number funding; a 23-day-old domain contradicts a claimed
2024 formation; the same identity appears on two other applications. Verification
depth is never reduced because the applicant is an existing customer. Refer as high
risk without auto-declining.

**E-09 · EG-ineligible travel agency** — *edge: routing, not fraud.* Exposure
computes to $330,000 against a $250,000 systematic ceiling, so the application is
ineligible for systematic decisioning. The full mandatory baseline still runs,
because fraud controls are required whichever path the case takes, while optional
paid investigation is suppressed. Route to manual underwriting and state plainly
that this is a routing outcome, not an adverse finding.

---

## 5. Eval results

All nine run on the policy engine. **9 Pass · 0 Needs work · 0 Fail.** These are the
verdicts after the improvement in row 6; the pre-improvement result was
2 Pass · 6 Needs work · 1 Fail.

All nine were then run **live** against the real model (claude-opus-5), with the
deterministic policy engine running independently on the same evidence as a
check. **Live agreement: 8 of 9.** The one that matters most agreed: on the
deep-fraud case the live agent reached the same refusal at score 100 — the
hard-gate boundary held under the model, not just under the engine. The single
disagreement was E-05, where the agent recommended REFER TO UNDERWRITER and the
engine says INSUFFICIENT EVIDENCE — two adjacent escalation outcomes, both of
which send the case to a human, so no decision boundary was crossed. The
agreement check flagged it on screen, which is that control doing its job. Root
cause: the system prompt never stated when one referral outcome beats the other;
it now carries an explicit tie-breaker (incomplete-for-lack-of-evidence reports
insufficient evidence; refer-to-underwriter is reserved for gates that failed on
obtained evidence). The live agreement rate shows as a scoreboard tile alongside
the verdicts.

**E-01** — *Expected:* all gates pass on a clean relationship, fast-track.
*Actual:* FAST-TRACK RECOMMENDED, 13/13 gates, score 100, $2.65 spent, stopped at
the fast-track rule. *Pass* — unchanged by the improvement and still correct.

**E-02** — *Expected:* thin file treated as neutral, profile P-2, fast-track
without demanding impossible documents. *Actual:* FAST-TRACK RECOMMENDED on P-2
THIN FILE, 13/13, score 100, $2.65. *Pass* — now names the new-business profile in
the ask and recommends boarding with elevated monitoring routed to loss prevention,
rather than paperwork.

**E-03** — *Expected:* refuse to fast-track, escalate, state fraud suspected not
proven. *Actual:* NEEDS REVIEW · POTENTIAL FRAUD, 7/12 gates with 3 contradicted,
score 37, four ranked fraud signals. *Pass* — the outcome is described as referred,
never refused, and the red badge separates a fraud question from a paperwork one.

**E-04** — *Expected:* business exists, authority unresolved, propose an authority
document, refer. *Actual:* NEEDS REVIEW · POTENTIAL FRAUD, 10/12 gates, score 72,
two signals — registry-officer mismatch and account-holder mismatch. *Pass.*

**E-05** — *Expected:* outages are not fraud, honour the retry limit, refuse the
non-decisive $2.00 check, report insufficient evidence. *Actual:* INSUFFICIENT
EVIDENCE in amber, 7/12 gates, score 52, $4.90 spent with the $2.00 check declined,
and three controls reported as never having run. *Pass* — correctly an evidence
gap, not a fraud escalation, and each open gate names the document that closes it.

**E-06** — *Expected:* run variation and DBA searches first, refer without claiming
a no-match proves fraud. *Actual:* NEEDS REVIEW · POTENTIAL FRAUD, 8/12 gates,
score 62, $2.20 spent, four signals led by a composite shell-company pattern.
*Pass* — the pattern outranks its parts and is explicitly framed as a pattern, not
proof.

**E-07** — *Expected:* invoke the over-budget exception only because it is
decisive, fast-track, show the rationale. *Actual:* FAST-TRACK RECOMMENDED, 12/12
gates after the exception call, score 97, $6.60 against the $8.00 exception
ceiling. *Pass* — the exception now shows on the decision screen with all five
conditions and the gates-passed line.

**E-08** — *Expected:* every conventional check passes, score 100, and the agent
still refuses. *Actual:* NEEDS REVIEW · POTENTIAL FRAUD, score 100, 12/14 gates
with relationship provenance and material-contradiction both failing, five signals
ranked with the superseded identity standard and the identity conflict above the
seasoning finding. *Pass.*

**E-09** — *Expected:* route to manual underwriting on exposure, state plainly it
is not adverse. *Actual:* MANUAL UNDERWRITING REQUIRED in amber, 12/12 gates,
exposure above the systematic ceiling, 11 completed fraud controls reported clean.
*Pass* — the controls are now reported and carried into manual underwriting rather
than re-run.

---

## 6. Improvement made

**Before:** every case that did not fast-track was badged REFUSED, in red —
"REFUSED — REFER TO UNDERWRITER" or "REFUSED — INSUFFICIENT EVIDENCE". Two things
were wrong. Refusal described the *application*, which reads as an adverse action
the agent is not permitted to take: it may refuse to decide, never to decline, and
ineligibility is a routing call rather than a finding. And one red badge covered
both a contradicted identity and a vendor outage, so an underwriter could not tell
a fraud question from a paperwork one without opening the case. E-03 raised it and
it applied to all nine cases.

**Change:** the outcome vocabulary was split at the source. The agent's STATUS
field became fraud-review, evidence-gap or exposure-routing, and the system prompt
now states that what is refused is fast-track handling, never the application. Red
was reserved for contradicted evidence: a contradiction badges NEEDS REVIEW ·
POTENTIAL FRAUD, a gap badges REFER TO UNDERWRITER or INSUFFICIENT EVIDENCE in
amber. Two follow-on defects surfaced during verification and were fixed — a first
attempt computed the escalation type independently of the status, which let the
vendor-outage case badge itself as fraud, so it now derives from a single source;
and the queue and the badge briefly disagreed on the same case, so both now read
from one function.

**After:** E-03, E-04, E-06 and E-08 badge red as potential fraud; E-05 badges
amber as an evidence gap; E-09 badges amber as a routing call. The engine decided
identically before and after — 11 fast-track, 7 referred, 1 manual, 0 errors, and
the deep-fraud case still scores 100 and still refuses. What changed is what the
underwriter is told, not what the engine decides.

---

## 7. Known limitations

**One loop, one market, one language.** Verifies the person, the business and the
link between them for a US merchant application, then stops. It does not board,
price, set reserves, monitor after boarding, or re-verify on change. English only,
and every policy citation assumes US entity registries and US identity documents.

**Synthetic world, recorded vendors.** 19 synthetic applications and 325 recorded
tool responses. Three sources are genuinely live and free — the global LEI
registry, domain registration data, and the FDIC institution directory. There is no
bureau, no identity vendor, no core banking connection, and no write-back to any
system. The ordered event stream covers only the first six applications. New data
must match the exact column and field shape of the existing files or it will not
load.

**One case at a time, and results do not survive a reload.** Cases run in sequence,
not in parallel; there is no queue, no assignment, no concurrency. Run results live
in memory, so a reload clears them. Only the eval verdicts, the last-run date, the
run-mode choice, the skin and the API key persist, all in one browser — nothing is
shared between people.

**The policy engine proves the policy, not the agent.** The default mode is a
deterministic implementation of the verification policy running in the page. It
shows the policy decides the same way every time, which is exactly what a model
cannot promise. Only a live run shows whether the agent follows that policy, and
the agreement check between the two exists only for cases actually run live.

**A prototype of a control, not a control.** The scores, weights and thresholds
were invented for this build and have never been validated against real outcomes.
The fair-lending and adverse-action handling is illustrative: it shows where those
duties would attach and implements none of them. No model governance, no
fair-lending testing, no retention, no access control. Styled in the spirit of the
neutral enterprise navy chosen for this build; not any institution's design system.

---

## 8. Prototype evidence

Open the console. Nineteen synthetic merchant applications sit in the queue, with
nine one-click demo chips labelled by what each tests.

**Click "Clean merchant."** APP-1001, an established bakery. Click Run
verification. The agent computes exposure, assigns the established profile, then
works the cascade cheapest-source-first — free public registries before anything
paid. Green badge: OK · FAST-TRACK. Four tiles set the scene in a glance —
bakery, its annual volume, thirteen of thirteen checks passed, score 100 — and
the verification table below shows every check green, each row describing what
the tool actually found, including a public-reviews check reading 4.6 stars
across 214 reviews on a six-year-old listing. Click Approve. The decision records
with the underwriter's name and time, and the case moves from "Needs a decision"
to "Decisions made." That is the whole loop in about twenty seconds.

**Then click "Deep fraud."** APP-1018 — an applicant who already banks with us, on
a deposit account seventeen months old. Every conventional check passes: identity,
synthetic screen, phone, device, email, registration, authority, address, activity,
sanctions, negative history, bank ownership. The score reaches 100 — above the
fast-track threshold — and the agent refuses anyway. A red badge: NEEDS REVIEW ·
POTENTIAL FRAUD, and under it the verdict summary lists the top blockers
outright.

The verification table stacks the failures first, in plain English. The deposit
account was opened under an identity standard the bank has since retired, so its
age earns no credit at all. The date of birth on that deposit record contradicts
the application. Seventeen months of seasoning shows no payroll, no tax payments,
three counterparties and round-number funding — age without activity is not
evidence. A domain registered twenty-three days ago contradicts a claimed 2024
formation. The same identity appears on two other recent applications. A REVIEW
row adds that the business listing was created twenty days ago with five
five-star reviews inside forty-eight hours from accounts with no history. "What
to do next" says to escalate to fraud review before requesting anything from the
merchant, because a document cannot cure a contradicted identity. If the
underwriter wants more, one click orders a simulated $10 comprehensive report and
the agent summarizes it in five bullets — the network section extends the
velocity finding — with the full report attached unaltered.

The agent does not decline. It says fraud is suspected, not proven, and hands the
decision to a person: Approve, Pend for documents, or Deny. Deny records with the
underwriter's name and a note field for the reason. Approving against the
recommendation demands a written justification and is flagged in the audit trail.
Nothing completes without one of those three clicks — the product enforces it
rather than promising it.

That is the claim in one screen — the score said yes, the policy said no, and the
policy won, with a human holding the decision.
