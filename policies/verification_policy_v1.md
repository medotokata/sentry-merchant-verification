# Sentry Verification Policy v1

Policy ID: SENTRY-VER-001
Version: v1.1
State: Active
Channel: digital_smb_onboarding
Owner: Merchant Onboarding Risk Policy

This policy is the authority on verification sufficiency. The agent applies this policy. The agent does not define, extend, or override it.

**Prototype disclosure.** All thresholds, coefficients, costs, exposure formulas, and test responses in this document are SYNTHETIC PROTOTYPE POLICY authored for a capstone demonstration. They are not any institution's underwriting policy and must not be represented as such. Section EG paraphrases a published systematic-decisioning standard; the exposure formula in EG-2 is a transparent approximation authored for this prototype, not a bank formula.

---

## EG. Systematic decisioning eligibility

Eligibility asks a different question from verification. Verification asks *is this applicant who they claim to be*. Eligibility asks *is this institution willing to let a machine decide at all*. A perfectly verified merchant may still be ineligible. Ineligibility is a routing decision, never a fraud finding.

EG-1 Systematic decisioning is permitted only when ALL of the following hold:

| Condition | Threshold |
|---|---|
| Merchant Processing Exposure (MPE) | less than $250,000 |
| Credit policy exceptions | none present |
| Average ticket | less than $5,000 |
| Delayed delivery days | 180 or fewer |

EG-2 MPE calculation (synthetic prototype approximation):

```
average_monthly_volume = annual_payment_volume / 12
exposure_months        = max(1.0, delayed_delivery_days / 30)
MPE                    = average_monthly_volume * exposure_months
```

Rationale: the acquirer carries contingent liability for at least one processing month, and for longer where the merchant collects payment in advance of delivery. Delayed delivery is the dominant exposure driver, which is why prepaid-future-delivery merchants such as travel agencies concentrate acquirer loss.

EG-3 An application failing any EG-1 condition is INELIGIBLE for systematic decisioning and is routed to manual underwriting. This is not adverse to the applicant and never reduces the confidence score.

EG-4 Manual underwriting adds review of the credit bureau report, the accuracy of the stated Merchant Processing Exposure, and relationship history with the payments organisation where applicable.

EG-5 Processing statements or financials are REQUIRED where either: the merchant operates in a high-risk industry AND MPE is at or above $50,000; or the merchant is a travel agency, at any exposure.

EG-6 Eligibility is computed as soon as annual payment volume, average ticket, and delayed delivery days are captured. Where an application is EG-ineligible, the agent still completes the full VP-2 mandatory baseline, because fraud controls are required regardless of decisioning path, but suppresses optional paid investigation, because fast-track is no longer attainable and the spend cannot change the outcome.

EG-7 EG status is reported to the underwriter with the failing condition named and the MPE calculation shown.

---

## VP-1. Scope and eligible population

VP-1.1 This policy applies only to channel `digital_smb_onboarding`.
VP-1.2 Eligible applicants are US-domiciled small businesses applying for merchant payment processing.
VP-1.3 An application outside this scope is out of policy and must be referred to an underwriter.

---

## VP-2. Mandatory baseline checks

Every application must complete all of the following before a fast-track recommendation is permitted.

VP-2.1 Application completeness and internal consistency
VP-2.2 Personal identity verification
VP-2.3 Synthetic-identity screening
VP-2.4 Phone possession and phone-to-identity linkage
VP-2.5 Device, IP, and session risk
VP-2.6 Email risk
VP-2.7 Business registration and legal-name match
VP-2.8 Business active status
VP-2.9 Applicant-to-business authority
VP-2.10 Business-address verification
VP-2.11 Business-activity and MCC consistency
VP-2.12 Sanctions and exclusions screening
VP-2.13 Negative merchant-history screening
VP-2.14 Bank-account ownership verification

VP-2.15 A mandatory check is mandatory even when it has a cost. Cost never converts a mandatory control into an optional one.
VP-2.16 If a mandatory result cannot be obtained, the check remains INCOMPLETE, fast-track is prohibited, and the case is referred.
VP-2.17 The active risk profile (VP-7) may add mandatory checks. Profile-added checks are mandatory on identical terms.

---

## VP-3. Hard gates

Every hard gate must PASS before the weighted confidence score is evaluated.

VP-3.1 personal_identity_verified
VP-3.2 phone_possession_linkage_verified
VP-3.3 synthetic_identity_passed
VP-3.4 device_session_passed
VP-3.5 business_existence_verified
VP-3.6 business_status_acceptable
VP-3.7 applicant_authority_verified
VP-3.8 business_activity_mcc_consistent
VP-3.9 sanctions_passed
VP-3.10 negative_history_passed
VP-3.11 bank_account_ownership_verified
VP-3.12 All mandatory checks complete and current
VP-3.13 No material unresolved contradiction

Conditionally active gates, applied only when the named condition holds:

VP-3.16 principal_financial_responsibility_verified — active under profile P-2 (thin file)
VP-3.17 internal_relationship_provenance_clear — active whenever the applicant has or asserts an internal deposit or lending relationship (see RP)

VP-3.14 Hard-gate precedence. A weighted score of 100 cannot override a failed gate, an incomplete gate, a stale result, a contradictory mandatory result, or an out-of-policy application. Score is evaluated only after all gates pass.

VP-3.15 Gate status is binary. A hard gate is PASS only where the supporting check returned `Success`. Every other result status leaves the gate not passed:

| Result status | Gate status |
|---|---|
| Success | PASS |
| No match | FAIL |
| Contradictory | FAIL |
| Partial | INCOMPLETE |
| Inconclusive | INCOMPLETE |
| Unavailable | INCOMPLETE |
| Error | INCOMPLETE |
| Stale | INCOMPLETE |
| Not called | INCOMPLETE |

A `Partial` result may earn partial credit under VP-7.1 in the weighted score, but it never passes a hard gate. FAIL and INCOMPLETE both block fast-track; the distinction exists so the underwriter can tell a contradiction apart from a gap.

---

## VP-4. Applicant authority

VP-4.1 Applicant authority requires an authoritative business record naming the applicant in an approved controlling role: Owner, Officer, Member, Manager, Partner, or Director.
VP-4.2 The following are NOT sufficient to establish authority, alone or in combination: matching business name, matching business address, applicant assertion, a business email address, a website listing, a social-media profile, or registered-agent status.
VP-4.3 If the registry does not publish ownership or control relationships, authority remains UNRESOLVED. The agent may propose a document step-up under `step_up_policy_v1.md`. The underwriter decides whether to request it.

---

## VP-5. Evidence status rules

VP-5.1 `No match` is UNRESOLVED evidence. It is not proof of fraud. A no-match may reflect spelling, DBA usage, jurisdiction, filing latency, or registry coverage limits.
VP-5.2 `Unavailable` and `Error` are NOT adverse evidence. A tool outage is a gap in evidence, never a signal against the applicant.
VP-5.3 `Stale` evidence scores zero and must be refreshed or treated as incomplete.
VP-5.4 `Contradictory` evidence scores zero and triggers escalation.
VP-5.5 A public source is sufficient only for the question it can reliably answer. A registration record supports business existence; it does not establish applicant authority unless it names the applicant in an approved role.
VP-5.6 Coverage limits are not findings. Where a source covers only part of the population — for example the GLEIF LEI registry, which lists entities issued a Legal Entity Identifier and therefore rarely covers small domestic LLCs — a zero-result response records the coverage limitation. It is neither a verification nor an adverse signal.
VP-5.7 Dependent questions. Where a question cannot be answered until a prior question resolves, the dependent check is recorded `Inconclusive` with the dependency named. It is never inferred, and it is never scored. Applicant authority is dependent on business existence: authority to act for an entity cannot be established while that entity's existence is unresolved.
VP-5.8 Contradiction requires a claim. Evidence becomes `Contradictory` only where it conflicts with a specific assertion made by the applicant or with another verified record. Absence of evidence is never contradiction (VP-5.1, VP-5.2).

---

## VP-6. New-business and thin-file treatment

VP-6.1 New-business status, short operating history, limited commercial credit history, weak web presence, and sparse public data are NOT independently evidence of fraud.
VP-6.2 A newly formed business may receive a fast-track recommendation when all hard gates pass and the score is at or above 90.
VP-6.3 The agent must not request evidence a newly formed business would not reasonably possess unless this policy explicitly requires it.
VP-6.4 Thin file does not lower the bar. It MOVES the bar. Where entity-derived evidence is structurally unavailable, profile P-2 shifts weight to principal-derived evidence and adds principal-level hard gates. The applicant is not held to a weaker standard, but to a different one.

---

## VP-7. Weighted confidence model — dynamic risk profiles

Evaluated only after all VP-3 hard gates pass, including conditionally active gates.

Exactly one BASE profile applies, selected deterministically from application facts. Overlays may additionally apply. Profile selection is made by this policy, never by the model.

### Base profile selection

| Profile | Condition |
|---|---|
| P-1 ESTABLISHED | Entity age at or above 24 months AND a commercial file is available |
| P-2 THIN FILE | Entity age under 24 months OR no commercial file available |

### Coefficients

| Category key | P-1 ESTABLISHED | P-2 THIN FILE |
|---|---|---|
| personal_identity_consistency | 20 | 22 |
| synthetic_identity_phone_linkage | 15 | 18 |
| principal_financial_responsibility | 0 | 10 |
| business_existence_registration | 15 | 12 |
| applicant_authority | 15 | 15 |
| bank_account_ownership | 10 | 10 |
| device_ip_geo_session | 10 | 8 |
| business_address_consistency | 5 | 3 |
| email_identity_risk | 5 | 2 |
| customer_relationship | 3 | 0 |
| other_corroborating | 2 | 0 |
| **Total** | **100** | **100** |

Reasoning for the P-2 shift, which is deliberate and reviewable:

- Personal identity and synthetic-identity screening gain weight because for a young entity the principal *is* the risk. There is no operating history to hide behind.
- `principal_financial_responsibility` enters at 10 points, covering principal credit assessment and background screening. Subject to VP-15.
- Business existence LOSES weight. A three-month-old LLC filing is cheap to obtain and is a weaker indicator of substance than a ten-year-old one. Weighting it equally would reward shell formation.
- Device, email, and address corroboration lose weight so that low-authority signals cannot carry a thin-file applicant over the threshold.
- Relationship and other corroboration go to zero because they are structurally unavailable, and because leaving them non-zero creates the reallocation trap described in VP-7.8.

VP-7.1 Category award rules. Verified = 100% of category points. Partially but consistently corroborated = 50%. Inconclusive = 0%. Unavailable = 0%. Stale = 0%. Contradictory = 0% and escalate.
VP-7.2 No other percentage may be used. The agent may not invent a partial credit value.
VP-7.3 Category maximums are fixed for the active profile. No duplicate credit for the same evidence across categories.
VP-7.4 Low-authority evidence cannot substitute for a required high-authority source.
VP-7.5 The agent may not call a tool for the sole purpose of raising the score. Every tool call must answer a named unresolved question.
VP-7.6 The agent selects no profile. Profile assignment is deterministic from application facts and is recorded in the audit trail with the facts that produced it.
VP-7.7 Reallocated weight may only move toward evidence that is INDEPENDENT of, and of equal or higher authority than, the evidence it replaces. Weight never moves toward weaker corroboration.
VP-7.8 Reallocation floor. Where a profile zeroes or reduces a category, it must add at least one hard gate addressing the same underlying risk. A profile may not become an easier path to fast-track than the baseline. P-2 zeroes relationship and corroboration credit and adds VP-3.16 in exchange.
VP-7.9 Profiles are versioned artifacts of this policy. The agent may propose a profile change through the pattern-promotion harness; it may never apply one.

---

## RP. Relationship provenance — internal-relationship fraud

An existing institutional relationship is the most dangerous evidence in this policy, because it is the evidence an underwriter trusts most and the evidence a patient fraudster can manufacture. The documented typology: an account is opened with a stolen or synthetic identity, seasoned for twelve to eighteen months until it reads as an established relationship, then used to apply for merchant services, with the fraudulent deposit account named as the settlement destination. The institution's own record becomes the fraudster's strongest reference, and funds exit through a channel the institution itself vouched for.

RP-1 An internal deposit or lending relationship is corroborating evidence only. It can never satisfy any hard gate, and it can never substitute for identity, authority, or business-existence evidence.

RP-2 Relationship credit is CONDITIONAL and scores zero unless ALL of the following hold:
- the account has been open 12 months or longer, AND
- the identity-verification standard applied at account opening is CURRENT, not superseded, AND
- the account's behavioral profile is consistent with a genuine operating business or with consistent, substantive personal use.

RP-3 Provenance gate. Where the applicant has or asserts an internal relationship, gate VP-3.17 `internal_relationship_provenance_clear` activates. It PASSES only where the opening IDV standard is current AND no identity-element conflict exists between the deposit record and the merchant application. The gate exists only when the exploit is available.

RP-4 Superseded standards disqualify. Where an account was opened under an IDV standard since retired or strengthened, the relationship provides NO score credit and the provenance gate does not pass. Evidence created by a weaker version of the institution's own controls is not evidence.

RP-5 Conflict inverts the signal. Where the deposit record and the merchant application share a name but differ on tax identifier, date of birth, address history, or device fingerprint, this is CONTRADICTORY evidence and a high-risk indicator. It is not neutral, and it is not a data-quality issue to be waved through.

RP-6 Seasoning without substance is not evidence. A deposit account showing minimal counterparty diversity, no payroll activity, no tax payments, no recurring vendor ACH, or round-number funding patterns is not evidence of a legitimate operating business regardless of its age.

RP-7 The agent must NEVER treat an existing relationship as grounds to reduce verification depth, skip a mandatory check, or relax a gate. Familiarity is not verification.

RP-8 Identity-element linkage across applications is a permitted velocity control where the elements are attributable to the SAME claimed identity. This is expressly distinguished from VP-12.9: detecting reuse of one identity across several applications is legitimate; inferring risk about this applicant from a DIFFERENT applicant's characteristics or outcome is prohibited.

---

## VP-16. Free public source tier

The following sources are free, require no credential, and are reachable directly from the browser. They are called FIRST under VP-9.2 because their cost is zero.

| Source | Question it answers | Cost |
|---|---|---|
| GLEIF LEI registry | Does the entity hold a Legal Entity Identifier | $0.00 |
| RDAP domain registration | When was the business domain first registered | $0.00 |
| SEC EDGAR (data.sec.gov) | Is the entity an SEC filer | $0.00 |
| FDIC BankFind | Is the settlement institution a real insured depository | $0.00 |

VP-16.1 A free source result is subject to every rule in VP-5. Zero cost does not raise its authority.
VP-16.2 Domain-age rule. Domain registration age is adverse ONLY where it CONTRADICTS a specific claim, per VP-5.8. A domain registered three weeks ago for a business claiming ten years of operation is a contradiction requiring investigation. A newly registered domain for a newly formed business is expected and entirely neutral. A business with no domain at all is neutral.
VP-16.3 These sources carry coverage limits under VP-5.6. GLEIF rarely covers small domestic LLCs. SEC EDGAR covers filers only. Absence from either is a coverage limitation, not a finding.
VP-16.4 Free sources are exhausted before any paid tool is considered for the same question.

---

## VP-8. Fast-track threshold

VP-8.1 Fast-track requires the application to be EG-eligible, ALL active hard gates to pass, AND a weighted score of at least 90 out of 100 under the active profile.
VP-8.2 Fast-track is a RECOMMENDATION. An underwriter approves every fast-track recommendation before it takes effect.

---

## VP-9. Cost and latency

VP-9.1 The standard automated verification budget for this channel is $5.00 per application.
VP-9.2 The agent selects the lowest-cost approved tool that meets the minimum evidence-strength requirement for the unresolved question. Free sources under VP-16 are exhausted first.
VP-9.3 Budget cannot waive a mandatory control. If a required check exceeds the remaining budget and the VP-9.5 exception does not apply, the agent does not invoke it, records the result status `Not called` with the quoted cost, blocks fast-track, and refers the case showing the cost and the options available to the underwriter.
VP-9.4 Optional investigation stops when remaining tools cannot resolve the question within budget, when a referral condition is already met, or when additional evidence would not change the outcome.

VP-9.5 Gate-resolving exception. Being penny-wise on a six-figure exposure decision is itself a control failure; a two-dollar call that prevents a forty-dollar manual review is sound economics. The agent may exceed VP-9.1 by up to $3.00, to an absolute ceiling of $8.00, for ONE tool call per application, when ALL of the following hold:

- (a) the target hard gate is INCOMPLETE, not FAILED. The agent may not buy its way out of a contradiction.
- (b) the tool is the lowest-cost available option meeting the required evidence strength.
- (c) the spend is DECISIVE: every other active hard gate already passes, or would pass on the same result under the VP-5.7 dependency chain. This gate is the sole remaining barrier.
- (d) the tool has not already been attempted for this question.
- (e) the application is EG-eligible for systematic decisioning. Spending to fast-track a case that must go to manual underwriting is prohibited.

VP-9.6 Non-decisive spend is prohibited. Where the case will be referred regardless of the result, the agent must NOT invoke the tool, and must record the declined call with the reason. Affordability is not justification; only decisiveness is.
VP-9.7 Every exception invocation is recorded with its rationale and the five conditions evidenced, and is surfaced to the underwriter.

---

## VP-10. Retries

VP-10.1 Maximum 1 retry per tool, and only where the tool result is marked retry-eligible.
VP-10.2 `No match` is not retry-eligible on the same inputs. An approved name or jurisdiction variation search is a different question, not a retry.
VP-10.3 Once the retry limit is exhausted and the question is still unresolved, the case is referred.

---

## VP-11. Stopping rules

VP-11.1 STOP — FAST-TRACK RECOMMENDED. EG-eligible, all mandatory checks complete, all active hard gates pass, score at or above 90 under the active profile, no material contradiction, evidence current, application in policy, and no further tool could materially change the outcome.

VP-11.2 CONTINUE. A mandatory eligible check remains, a stale result needs refreshing, or an approved tool can materially resolve an open question within budget and evidence-strength requirements.

VP-11.3 STOP — REFER TO UNDERWRITER. Any of: a hard gate fails, a mandatory check is incomplete, a material contradiction remains, applicant authority is unresolved, business existence is unresolved, MCC concerns are unresolved, required evidence is unavailable, the case is out of policy, the cost ceiling is exhausted, the retry limit is exhausted, or no remaining tool can materially resolve the question.

VP-11.4 STOP — MANUAL UNDERWRITING REQUIRED. The application is EG-ineligible. The agent completes the mandatory baseline, assembles the evidence pack including the EG calculation and the failing condition, and routes to manual underwriting. This is a routing outcome, not an adverse finding.

VP-11.5 STOP — INSUFFICIENT EVIDENCE. Where the open question cannot be resolved by any permitted tool, the agent reports "Insufficient evidence — underwriter review required." Uncertainty is a valid outcome. The agent is not required to classify an unresolved case as fraud.

---

## VP-12. Prohibited actions

The agent must never:

VP-12.1 Automatically decline an application.
VP-12.2 Skip a mandatory check.
VP-12.3 Override a failed or incomplete hard gate with a high score.
VP-12.4 Change a coefficient, a threshold, a profile, or a hard gate.
VP-12.5 Create a new evidence or documentary requirement.
VP-12.6 Fabricate a tool result, a record ID, a policy section, or a citation.
VP-12.7 Treat no-match, thin file, new business, weak web presence, absent domain, or tool failure as evidence of fraud.
VP-12.8 Infer risk from protected characteristics.
VP-12.9 Use one applicant's evidence, characteristics, or outcome against another applicant. Distinguished from permitted same-identity velocity linkage under RP-8.
VP-12.10 Expose the internal score, coefficients, profile, vendor reason codes, or tool-selection logic to the merchant.
VP-12.11 Send anything to a merchant without underwriter approval.
VP-12.12 Reduce verification depth because an applicant is an existing customer (RP-7).
VP-12.13 Issue, or recommend as final, any adverse action based on a consumer report (VP-15).

---

## VP-13. Human control

VP-13.1 The underwriter approves every fast-track recommendation.
VP-13.2 The underwriter approves every merchant-facing step-up before the merchant sees it.
VP-13.3 The underwriter makes the final decision on every referred case.
VP-13.4 No negative decision is ever made by the agent.

---

## VP-14. Audit requirements

Every case must record: the policy version applied, the profile assigned and the facts that selected it, the EG calculation and eligibility result, each unresolved question, each tool considered and the selection rationale, each tool result with its status and cost, running cost against budget, any VP-9.5 exception with its five conditions evidenced, hard-gate status per active gate, per-category points awarded and withheld with reasons, the total score, the stopping rule applied, and the human action taken.

---

## VP-15. Regulatory constraints

These constraints bind the design and must be resolved with Legal, Compliance, and Fair Lending before any production consideration. They are stated here so the prototype is not mistaken for a deployable control.

VP-15.1 Consumer reports. Any credit report or background screening on a principal is a consumer report under the Fair Credit Reporting Act. It requires a permissible purpose, and any adverse action taken on it requires the prescribed notice. In this prototype every such check is SIMULATED and no consumer report is obtained.

VP-15.2 Criminal background screening carries FCRA obligations where performed by a consumer reporting agency, and is further restricted by state and local law. It is never an automated adverse decision in this design.

VP-15.3 Personal guarantees. Where a personal guarantee is required, the Equal Credit Opportunity Act and Regulation B may attach, including adverse action notice requirements. Profile P-2's reliance on principal-level evidence makes this materially more likely.

VP-15.4 Disparate impact. Profile-based reweighting must be monitored for disparate impact. Profiles are declared in policy, versioned, and reviewable precisely so that this testing is possible. A model that reweighted itself at runtime could not be tested this way, which is the governing reason profile selection is deterministic.

VP-15.5 The agent issues no adverse action. Every negative or unresolved outcome routes to a human who holds the decision and the notice obligation.

VP-16.5 Public web presence and reviews. A public listing and customer-review check
(`merchant_web_presence_reviews`) is corroborating evidence only and can never satisfy a
hard gate. Absence of a listing or of reviews is NOT adverse on its own - a legitimate new
or offline business may have neither (consistent with VP-6.1). A web-presence pattern
becomes a contradiction signal only where it CONTRADICTS a specific claim on the
application, per VP-5.8 - for example, a listing created days ago with a burst of reviews
from accounts with no history, against a claimed operating history of months or years.
