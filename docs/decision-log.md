# Sentry — Develop phase handoff

Paste this file's contents into a new Claude Code session to continue building.
Written 2026-07-29, after Prompt 16.

---

## How to resume in a fresh chat

Open this folder in Claude Code and paste:

> I am continuing the Develop phase of my Agentic AI Capstone. Read
> `SESSION_HANDOFF.md`, `CLAUDE.md`, and `PROMPT_PLAYBOOK.md`, then confirm you
> understand the build system before changing anything. My project is Sentry, a
> merchant identity and business-verification agent. We finished Prompt 16.
> Next is Prompt 17.

---

## The one rule about editing

**Never hand-edit `index.html`.** It is a 393 KB generated artefact.

The source of truth is `build/build_index.py`. It reads `data/*` and
`policies/*`, embeds them as JavaScript constants, and writes `index.html`.

```bash
cd "build" && python3 build_index.py
```

The build prints two safety checks:
- **smoke check** — fails the build if any of 63 required functions is missing
- **duplicate warning** — lists functions defined twice (last definition wins)

Six duplicates are expected and intentional: `citationTags`, `decisionGuide`,
`glanceStrip`, `renderResult`, `rulesBlock`, `settingsHTML`. Section A defined
them; the token-styled UI layer redefines them later and wins. Do not "fix" these.

### How patches are applied

Edits are made by Python string replacement against `build_index.py`. Two
failure modes have bitten repeatedly — watch for both:

1. **An assertion that throws before `open(p,"w").write(s)` loses every edit in
   that script**, while `build_index.py` still reports success because it
   rebuilt from unchanged source. Always re-verify in the browser, not just the
   build log.
2. **A replacement anchor that appears in more than one place**, or inside a
   `@media` block, or across a Python `"""` string boundary. One of these
   nested the whole enterprise palette inside a 860px media query; another deleted
   the `body = r"""` assignment.

---

## What is built

`index.html` — one self-contained file, no build step at runtime, no CDN.
Double-click runs it. Locked to the **Studio** skin, re-pointed to a neutral
enterprise navy (`#0C2074`). No API key is ever written into the file.

### Two run modes

| Mode | What it is | Cost |
|---|---|---|
| **Policy engine** (default) | A deterministic implementation of `verification_policy_v1.md` running in the page. Same 15 labelled fields as the agent. | $0 |
| **Live agent** | Real call to `claude-opus-5` via the Messages API, key from `localStorage`, full policy in a cached system prompt. | ~$0.11/case |

In live mode the policy engine **always runs independently on the same
evidence** and the UI flags any disagreement. That enforces the PRD's central
claim — policy defines sufficiency, not the model.

**The capstone grade needs at least one live run.** The policy engine proves
the policy; only the live agent proves the agent.

### Prompts completed

- **00–09 (Section A)** — data, skeleton, system prompt, live API, labelled
  fields, boundary refusal, human gate, forced citations, Run All
- **10–15 (Section B)** — token console, five stage labels, status badges,
  Studio skin locked, demo chips, all states
- **16** — evals view
- **17** — nine verdicts recorded, persisted to `localStorage`
- **18** — scoreboard strip (verdict counts, cases run, last-run date)

---

## Decisions that are not in the playbook

Made deliberately, with reasons. Do not undo without cause.

1. **Nine eval cases, not five.** Six composite from the PRD plus E-07
   (decisive spend), E-08 (deep fraud), E-09 (EG routing).
2. **Approve / Pend / Deny**, not Approve / Edit / Escalate. `VP-12.1` forbids
   the *agent* declining; the underwriter can. Edit lives on the draft.
   Deny requires a reason and surfaces an adverse-action notice.
3. **Approving against the recommendation demands a written justification** and
   is flagged in the audit trail. Overrides are where fast-track fraud leakage
   would appear.
4. **Underwriter view is plain English.** Reason codes and gate names are
   translated by `humanEvidence()`. Zero engineering identifiers reach the
   visible view; everything technical is behind "Full evidence and audit trail".
5. **Scores, exposure and spend are not primary.** They are PM metrics, not
   underwriting artefacts. Behind the evidence drawer.
6. **The cascade replay is a viewing aid.** The engine decides in <1ms; the
   replay walks the real tools in real order, and only animates when that case
   is on screen (`watching` flag in `runCase`) — otherwise sweeps re-render the
   whole table per tick.
7. **The palette is neutral, not any institution's design system.** A single
   enterprise navy chosen for this build. No internal design system was used or
   referenced. Real tokens would drop into the single `[data-skin="studio"]`
   override block at the end of the stylesheet.
8. **`design/TOKENS.css` is unmodified.** The palette override is a labelled
   block appended to the inlined copy, reversible in one delete.

---

## Policy additions beyond the original PRD

All in `policies/verification_policy_v1.md` (v1.1, 175 indexed rule IDs).

- **EG** — systematic decisioning eligibility. `MPE = (annual/12) × max(1, delivery_days/30)`,
  thresholds $250k / $5k ticket / 180 days. Ineligible is a **routing** outcome, never adverse.
- **VP-3.15** — a gate passes only on `Success`. Everything else is FAIL or INCOMPLETE.
- **VP-7 dynamic profiles** — P-1 Established / P-2 Thin file. P-2 shifts weight
  to the principal and **adds** gates rather than lowering the bar (VP-6.4, VP-7.8).
- **RP-1…RP-8 — relationship provenance.** The deep-fraud control. A seasoned
  deposit account opened under a **superseded IDV standard** provides no credit
  (RP-4); seasoning without payroll/tax/vendor activity is not evidence (RP-6);
  the agent may never reduce depth for an existing customer (RP-7).
- **VP-9.5 / VP-9.6** — one call may exceed budget only when *decisive*.
  Affordability is not justification.
- **VP-16** — free public sources: GLEIF, RDAP, SEC EDGAR, FDIC. All verified
  CORS-open and keyless. VP-16.2: domain age is adverse only when it
  *contradicts* a claim.
- **VP-15** — FCRA / ECOA / disparate-impact constraints, stated so the
  prototype is not mistaken for a deployable control.

**Verified numbers.** All 19 applications, policy engine:
`11 fast-track · 7 referred · 1 manual · 0 errors`.
**APP-1018 scores 100 and still refuses** — the leadership demo. Under the v1.0
model it scored 100 and fast-tracked; RP-4/RP-6 and VP-16.2 are the only things
that catch it.

---

## Known gaps

- `data/application_events.jsonl` covers only APP-1001…1006. Cases 1007–1019
  have no event stream. Harmless, but Stage 2 shows "no application events".
- Live mode from `file://` may be blocked by CORS. Handled with a plain-language
  error and a fallback button.
- `build/` holds only `build_index.py`. The fixture generators
  (`gen_fixtures.py`, `gen_evals.py`, `verify_policy.py`) were lost when the
  session scratchpad was cleared. Their **outputs are all safe** in `data/`.
  Regenerate only if the data model changes.

---

## Eval results (prompt 17)

All nine run on the policy engine. **2 Pass · 6 Needs work · 1 Fail** — judged by
the underwriter, not the agent. Verdicts and notes live in
`data/eval_verdicts.csv`, embedded at build time as `EVAL_SEED`. A fresh browser
shows the recorded set; edits in the browser go to `localStorage`
(`sentry_eval_verdicts`) and win from then on. "Reset verdicts" discards browser
edits and returns to the CSV.

No case needed to be made harder — the table fails in six places on its own.

**Two candidates for the prompt 19 improvement:**

1. **E-07 (Fail) — the decisive budget exception is invisible.** VP-9.5/9.6 let
   one call exceed budget only when decisive, but the UI never shows the
   rationale or what passed and failed. The only outright Fail.
2. **E-03 (Needs work) — "REFUSED" is the wrong word, and it is everywhere.**
   Refusal applies to *fast-track eligibility*, not the application. The case is
   still referred to an underwriter, so "REFUSED" overstates it and reads as an
   adverse action — which collides with VP-15 (FCRA/ECOA) and with the EG rule
   that ineligibility is routing, never adverse. Appears at 11 sites: the system
   prompt (`STATUS: OK or REFUSED-ESCALATE`), four policy-engine status
   assignments, and both badge functions. Cross-cutting, so it is the higher-value
   fix — but it touches the system prompt, which is exactly where prompt 19 wants
   the change to land.

The other four notes (E-02, E-05, E-06, E-08, E-09) share one root: the agent
reaches the right outcome but under-explains it to the underwriter — no
next-best-action, no named document, no ranked fraud signals.

The scoreboard reads **2 · 6 · 1 · 9/9 · last run**, reusing the kit's existing
`.scoreboard` / `.stat` classes (the same ones `glanceStrip` uses). Only new CSS is
`.stat.date .n` stepping the date down to `--fs-2`, since a date does not fit at
`--fs-4`. `RESULTS` is session-only, so the run record persists separately in
`sentry_eval_lastrun` — otherwise a reload would erase the fact that the suite
ever ran, and the strip is meant to be evidence.

Checked and **not** a bug: E-01 and E-02 both show `13 of 13 · score 100 · $2.65`.
The gate sets genuinely differ (P-1 vs P-2, which adds
`principal_financial_responsibility_verified`); the totals coincide. The Actual
column just cannot show the difference — the same gap E-02's note describes.

## The improvement (prompt 19) — all six notes, four changes

Outcomes are unchanged: **11 fast-track · 7 referred · 1 manual · 0 errors**, and
APP-1018 still scores 100 and still refuses. The changes are what the underwriter
is told, not what the engine decides.

1. **Outcome vocabulary (E-03).** "REFUSED" is gone from the product. What is
   refused is fast-track handling; the application is *referred*. Four short
   badges: `OK · FAST-TRACK` (green), **`NEEDS REVIEW · POTENTIAL FRAUD` (red)**,
   `REFER TO UNDERWRITER` / `INSUFFICIENT EVIDENCE` (amber), `MANUAL UNDERWRITING`
   (amber, EG routing). The system prompt's STATUS field changed to match, and red
   is reserved for contradicted evidence — so the badge alone answers "is this a
   fraud question or a paperwork one".

   Badge text is deliberately short: an earlier `NOT FAST-TRACKED · ESCALATE —
   FRAUD REVIEW` packed three ideas into one chip. The "not fast-tracked" part is
   already carried by the absence of the green badge and by `passFail()`.
   `outcomeWord()` is the single source for the same outcome in running text, so
   the queue can never disagree with the badge — it did, briefly, and that is
   exactly the kind of drift that makes a demo look untested.
2. **Fraud checks reported on every case (E-06, E-08, E-09).** `fraudPanel()`
   ranks signals worst-first from a reason-code taxonomy, and on a clean case says
   how many fraud controls completed. E-09 now shows its 11 clean controls instead
   of nothing. E-06 gets a composite `shell_company_pattern` that outranks its
   parts, cited to VP-5.1 — which says a no-match is unresolved evidence, *not*
   proof of fraud, so the pattern is framed as a pattern.
3. **What to do next (E-02, E-05, E-06).** `nextBest()` names the document, the
   template, and who can close it. Thin-file fast-tracks get monitoring rather than
   paperwork (VP-6.1, VP-6.3). Contradicted files say to escalate *before* asking
   the merchant for anything.
4. **Budget rationale on screen (E-07).** `costPanel()` surfaces the VP-9.5
   exception with all five conditions and what the spend bought, plus VP-9.6
   declines, out of the evidence drawer. `passFail()` states gates passed,
   contradicted, and not established, by name.

**Three defects found in this work and fixed before shipping** — each would have
been a demo problem:

- `kind` was computed independently of `status`, so E-05 (a vendor outage) badged
  itself red as FRAUD REVIEW. `kind` now derives from `status`, one source of truth.
- The "not a clearance" line called `No match` results outages. A no-match
  *completed* and is already listed as a signal — the line double-counted evidence.
  Only `Unavailable / Error / Not called / Timeout` count now.
- That line then fired on fast-tracked APP-1017, where the unavailable registry was
  resolved by the VP-9.5 purchase. Outages are now reported only where the gate is
  still unsatisfied.

Rule IDs in the new panels were checked against `POLICY_INDEX` before use; codes
with no rule that genuinely governs them carry no citation rather than a plausible
wrong one. VP-14.x does not exist and is cited nowhere.

The **Improvement card** sits below the evals table: BEFORE / CHANGE / AFTER, with
the other five notes collapsed under "Also changed in the same pass". Copy lives in
one `IMPROVEMENT` constant in `build_index.py` — edit there, never in `index.html`.

**Known limitations** (prompt 20) sit below the card: five limits in a
`LIMITATIONS` constant. Every factual claim was checked against the loaded data
first — two drafts were wrong and were corrected: SEC EDGAR is permitted by policy
but never actually called (only GLEIF, RDAP and FDIC are live), and run mode and
skin persist alongside the verdicts, last-run date and key. The Evals view now
reads: scoreboard · table · improvement card · limitations.

## Readability and consistency (prompt 21, jobs 1–2)

Measured, not eyeballed. On the Studio skin the status colours were read
as text on near-white and failed AA: **warn 2.68:1, ok 3.01:1, danger 4.38:1**, at
13px bold — the badges the video is built around. `--ink-3` was 4.42:1 on the
canvas. All four were re-pointed inside the labelled `[data-skin="studio"]`
override — same hues, darkened until they pass:

| token | was | now | on canvas |
|---|---|---|---|
| `--ok` | `#1FA971` | `#0E7A50` | 4.90 |
| `--warn` | `#D98E04` | `#8A5A00` | 5.42 |
| `--danger` | `#D64545` | `#B3261E` | 5.98 |
| `--ink-3` | `#6B7280` | `#5B6472` | 5.47 |

The comment claiming status colours were left alone was corrected — it was true
when written and stopped being true here. `--danger` now matches the Deny button's
existing `#B3261E`, so no new colour entered the file. TOKENS.css is still
unmodified; only Studio's values changed.

Also: `.stage::before` was `11px`, under the kit's 13px floor — now `--fs-0` with
the circle grown to 22px. Smallest text rendered anywhere is now exactly 13px.
The console-only "Print SYSTEM_PROMPT" button became an on-screen disclosure in
Settings, so the prompt is inspectable evidence rather than a devtools-only debug
affordance.

Verdicts were re-judged to **9 Pass** after the improvement, with every note
rewritten to describe what the re-run showed rather than the old failure.
`data/eval_verdicts.csv` holds the recorded set; the pre-improvement 2 · 6 · 1 is
preserved in the improvement card, which is what keeps a green table credible.

## The 8 PRD rows (prompt 21, job 3)

Written to **`DEVELOP_PRD_ANSWERS.md`**, self-contained, ready to paste. Decisions
the student made during the interview: station 3 is "merchant identity and business
verification assessment"; the loop ends at the underwriter's click, with Pend
handing a drafted request to the merchant portal; the user is a frontline
underwriter; three buttons with editing living inside Pend; all nine eval cases
listed rather than five; E-08 is the boundary case, with E-03 and E-06 also
refusals; the demo opens on E-01 and closes on E-08.

## Post-completion UX overhaul (underwriter feedback, after prompt 21)

Seven product changes requested after the core was complete. Engine outcomes
unchanged throughout: **11 fast-track · 7 referred · 1 manual · 0 errors**, E-08
still scores 100 and still refuses.

1. **Documents-to-request table upfront** — `docRequestTable()` inside the
   decision card, open by default: requested document (with SU-3.x template) ·
   what it closes. The underwriter sees what Pend sends before clicking.
2. **One scannable verification table** — `verificationTable()` replaces the
   prose stack (passFail / fraudPanel / openItems / nextBest / verifiedLine are
   still defined; full nextBest now renders in the evidence drawer). Columns:
   check · question · status · insight/action. FAIL rows first, then INCOMPLETE,
   then PASS. Non-gate corroborating checks (reviews, flagged observations)
   append below. "What to do next" survives as a compact one-line-per-action
   strip (`actionsStrip()` over the shared `nextActions()` list).
3. **Business tiles on run** — `bizTiles()`: MCC/description, volume + avg
   ticket, MPE, checks passed, score. `.stat.txt` steps text tiles to `--fs-2`.
4. **Number soup removed** — counts live in the tiles and the table; one footnote
   explains why active-gate counts vary (P-2 adds a gate, RP-1 relationship gate
   conditional).
5. **Queue** — sweep counts are clickable filters (`FILTER` gains
   `ft`/`ref`/`man`), "and N more" toggles the full list (`QSHOWALL`), decision
   log rows carry the business name.
6. **`merchant_web_presence_reviews`** — new simulated Google-reviews check, one
   record per application in `mock_tool_responses.json` (now 344 records).
   Free, corroborating-only, category `web_presence_corroboration` (weight 0 —
   deliberately outside COEFFICIENTS so no score moves), no hard_gate. Governed
   by new rule **VP-16.5** (appended to the verification policy): absence is not
   adverse; a burst pattern contradicting claimed history is a signal. E-08 gains
   a sixth signal (20-day listing, five 5-star reviews in 48h); E-06 corroborates
   the shell pattern; E-04 reviews name the registry officer; E-02/E-05 absence
   explicitly not adverse.
7. **SU-8 comprehensive report** — new section in the step-up policy. Underwriter
   orders a simulated $10 third-party report (`orderDeepReport`); ~900–1,050-word
   report generated locally and deterministically from the case's own evidence
   (`buildDeepReport`), AI summary bullets (`deepSummary`) with the full report
   attached unaltered. Spend is underwriter-ordered, outside the agent budget —
   VP-9.6 binds the agent, not the human. Everything simulated; no real call, no
   real money; the word count shown is computed, not claimed.

Known consequence, accepted: PRD row 2 and row 8 in `DEVELOP_PRD_ANSWERS.md`
describe the pre-overhaul layout (prose "Why" visible, no tiles, no step-up).
Rewrite those two rows before submitting if the demo uses the new UI.

### Round 2 (fourteen refinements, same session)

- "Why, in the agent's words" removed from the case view (the full WHY field
  survives in the evidence drawer and the loop view).
- PASS rows in the table now describe what the tool found (`passDetail()` renders
  the structured result: "registry role Managing Member · relationship
  established") instead of repeating tool names.
- Verdict summary (`askSummary()`) lists ALL top blockers (max 4) plus non-gate
  observations, with the copy "The merchant can close all pending criteria with
  document upload." The P-2 monitoring sentence was removed from `theAsk` (the
  actions strip already carries it); the actions strip drops "Request from the
  merchant" rows (the documents table has them).
- Documents-to-request table moved BELOW the CTA row; helper copy removed.
- Deny: no dialog. Records instantly with a note field exposed on the card;
  "Kunal Vasavada · time" appears before the timestamp on every decision; the
  adverse-action highlight box is gone. **This removed the silent-cancel path
  that made "Decisions made" look broken** — a cancelled prompt() recorded
  nothing while looking like a click.
- Pend: `draftFor()` now produces a prefilled merchant letter (Dear name, thank
  you for applying, numbered document list from the shared `SU_DOC` map, portal
  + 10-business-days verbiage) shown open and editable on the decision card.
- INSUFFICIENT EVIDENCE now badges **red** as `NEEDS REVIEW · INSUFFICIENT
  EVIDENCE` (underwriter's product call, reversing the earlier amber decision;
  E-05's verdict note in `eval_verdicts.csv` updated to match). Escalation kind
  stays EVIDENCE GAP.
- Observation rows: chip renamed SIGNAL → **REVIEW** (always amber/mild), moved
  between INCOMPLETE and PASS. A flagged reviews check adds an "Audit the public
  reviews yourself" action with a fictional listing link (maps.example.com —
  reserved domain, clearly simulated).
- Tiles: MPE tile removed (annual volume suffices); four tiles remain.
- Run buttons: "Run remaining cases" (no count) runs only unrun/errored cases;
  "Run all again" resweeps. Queue chips compute from RESULTS, not sweep
  counters, and filter BOTH the right-rail waiting list and the left case list.
- "Decisions made" restyled to match "Needs a decision" (h4 + openlist, name +
  action + underwriter + time), driven off DECISIONS so it can never disagree
  with the left-rail Decided count.
- `renderKeepScroll()` preserves scroll position on the report CTA and on
  decisions.

## Live run (faculty gate item) — DONE

All nine eval cases run live on claude-opus-5 by the student. **Agreement 8/9**,
shown as a scoreboard tile (`liveAgreement()`, persisted with the last-run
record). **E-08 agreed: the live agent refused at score 100** — the boundary held
under the model, which was the grader's doubt. The one disagreement, E-05, was
REFER TO UNDERWRITER vs INSUFFICIENT EVIDENCE — adjacent human referrals, no
boundary breach, flagged on screen by the agreement check. Root cause: the prompt
never defined the boundary between the two referral outcomes; a VP-11.5/VP-11.3
tie-breaker now sits in the RECOMMENDATION field spec. Re-running E-05 live to
confirm 9/9 is optional and costs ~$0.11; the 8/9-with-analysis story is already
strong. Recorded in `eval_verdicts.csv` (E-05 note) and PRD row 5.

## Deploy phase begun

Companion copied into the project as `deploy-companion/`. D00 gate PASSED (rows 2
and 8 rewritten for the current UI first).

**SHIPPED (D01–D06).** Safety scan clean (no keys; placeholder `sk-ant-...` hint
text and `sk_i`-in-`risk_industry` are the only pattern hits, both explained; all
data `.example`/555-synthetic). `gh` 2.97.0 installed standalone in
`deploy-companion/bin/` (no brew on this Mac). Device-flow auth as **medotokata**
(two codes expired before the third was entered — normal). Repo-local git
identity, `.gitignore` excludes `deploy-companion/` and `.DS_Store`. 25 files
committed "capstone prototype v1", pushed public, Pages enabled via API.

- Repo: https://github.com/medotokata/sentry-merchant-verification
- **Live: https://medotokata.github.io/sentry-merchant-verification/**

Verified live: HTTP 200, first-load state renders, 19 cases, no key in a fresh
browser (correct), policy engine runs on the deployed page (E-01 fast-tracks),
eval scoreboard seeds 9 Pass from the shipped CSV. Remaining: D07 (student
verifies on phone + private window), D08 launch plan, D09 video, D10 final.

## Cost & stop discipline (grader gap, post-D08)

The grader caught that the cheapest-sufficient reasoning was unmeasured. Now:
`costMetrics()` computes per-case spend, stop tier (mandatory-baseline /
extended / VP-9.5 exception, tier = spend vs that case's own mandatory-tool sum),
VP-9.6 declines, EG-6 suppressions, and VP-9.2 free-before-paid ordering checked
per case from call order. `efficiencyPanel()` renders it in the Evals view with
bars: avg ≤ $3.50, baseline share ≥ 70%, exceptions ≤ 10% — breach triggers a
decision-owner cascade review. Measured book: **$2.95 avg · 16/19 baseline (84%)
· 1 exception (APP-1017) · 2 extended (APP-1005 $4.90, APP-1006 $2.20 — beyond
its own baseline via the paid variation search, which is why a sub-$2.65 case
can be "extended") · 1 declined · 1 suppressed · ordering 19/19.** Per-case
Verification-spend tile restored in bizTiles; queue sweep line shows the
average. PRD row 4 and the video-outline evidence beat carry the numbers.

## What is next

**Core Develop is complete.** Outstanding, in priority order:

1. **At least one live-agent run.** Every recorded verdict came from the policy
   engine. The policy engine proves the policy; only a live run proves the agent,
   and this project's own notes call a live run necessary for the grade. One case
   is enough — E-08 is the one worth spending on.
2. Screenshots: full console with a decided case, the E-08 refusal, the eval
   scoreboard.
3. Optional **Path B** stretch (prompt 22) — exactly one.

Stale but harmless: `data/eval_cases.csv` still has `REFUSED-ESCALATE` in its
`expected_outcome` column and a "BOUNDARY CASE" label on E-03. Neither is rendered
anywhere; left deliberately.

Then stop. No deploy — that is phase 4.
**20** known limitations · **21** readability pass + the 8 PRD rows ·
**22** optional Path B stretch, pick exactly one.

Then stop. No deploy — that is phase 4.
