# Sentry Step-Up Policy v1

Policy ID: SENTRY-STEP-001
Version: v1.0
State: Active
Channel: digital_smb_onboarding

A step-up is a request for merchant-supplied evidence. It creates merchant friction, so it is a last resort and always requires underwriter approval before the merchant sees it.

---

## SU-1. Core rule

SU-1.1 Merchant friction is introduced only when merchant-supplied action is necessary to resolve a specific named question that background verification could not resolve sufficiently.
SU-1.2 The agent must attempt or consider all lower-friction background alternatives first and record which were attempted.
SU-1.3 A step-up may only address a question left open under `verification_policy_v1.md`. The agent may not invent a new evidence requirement.

---

## SU-2. Timing

SU-2.1 The merchant completes and submits the standard application without interruption.
SU-2.2 Step-ups are proposed only after submission.
SU-2.3 The underwriter approves every step-up before it appears in the merchant portal.

---

## SU-3. Approved step-up templates

Only these templates may be proposed. Each is bound to one unresolved question.

### SU-3.1 Business registration evidence
- Resolves: business existence unverified or registry no-match (VP-3.5).
- Acceptable evidence, any one of: state formation certificate or articles of organization; a current certificate of good standing; a state registry filing confirmation showing the entity name and status.
- Not acceptable as a substitute: a website, a social-media page, a business card, or a logo.

### SU-3.2 Applicant authority evidence
- Resolves: applicant authority unresolved (VP-3.7, VP-4.3).
- Acceptable evidence, any one of: an operating agreement or corporate resolution naming the applicant in an approved role; a state filing listing the applicant as an officer, member, or manager; a signed authorization from a verified officer of record.
- Not acceptable as a substitute: registered-agent listing, a matching surname, or a business email address.

### SU-3.3 Bank account ownership evidence
- Resolves: bank-account ownership unverified or name mismatch (VP-3.11).
- Acceptable evidence, any one of: a bank letter confirming the account holder; a voided check showing the account-holder name; a bank statement header showing the account holder and last four digits.

### SU-3.4 Identity re-verification
- Resolves: personal identity inconclusive (VP-3.1) where the cause is a plausible data-entry issue rather than a synthetic-identity indicator.
- Acceptable evidence: a government-issued photo ID submitted through the secure portal upload.
- NOT permitted where the synthetic-identity screen returned a high-risk or contradictory result. That case goes straight to the underwriter — see SU-5.1.

### SU-3.5 Business address confirmation
- Resolves: business-address conflict (VP-7, business_address_consistency category).
- Acceptable evidence, any one of: a utility bill, a lease agreement, or a business license showing the business name and address.

---

## SU-4. Required content of every proposed step-up

SU-4.1 The unresolved question, named.
SU-4.2 The evidence already reviewed.
SU-4.3 The background alternatives attempted or considered, and why each was insufficient.
SU-4.4 The specific evidence requested and the approved alternatives the merchant may choose from.
SU-4.5 The policy section that triggered it.
SU-4.6 Why this is the least-burdensome sufficient option.
SU-4.7 Draft plain-language portal wording for the merchant.
SU-4.8 Human approval state: Proposed, Approved, Edited, or Rejected.

---

## SU-5. Prohibited step-ups

The agent must not propose:

SU-5.1 A merchant-facing request where the case shows a high-risk indicator such as a synthetic-identity hit, a sanctions hit, or negative merchant history. Those cases go directly to the underwriter with no merchant contact.
SU-5.2 Evidence the merchant has already supplied.
SU-5.3 Evidence a newly formed business would not reasonably possess, such as multi-year financials or trade references, unless VP explicitly requires it.
SU-5.4 A generic document request not tied to one named unresolved question.
SU-5.5 Any request outside the templates in SU-3.
SU-5.6 More than two step-ups on a single application without underwriter direction.

---

## SU-6. Merchant-facing language rules

SU-6.1 Plain language. State what is needed and why, in one or two sentences.
SU-6.2 Never disclose the confidence score, the coefficients, vendor reason codes, hard-gate names, internal tool names, or the tool-selection rationale.
SU-6.3 Never state or imply that fraud is suspected.
SU-6.4 Always list the acceptable evidence alternatives so the merchant can pick the easiest one.

---

## SU-7. Underwriter actions

SU-7.1 Approve, Edit, or Reject the proposed step-up.
SU-7.2 Continue manual review without any merchant contact.
SU-7.3 Request different approved evidence.
SU-7.4 Batch-approve, permitted only where cases share the same policy version, the same trigger, the same unresolved-question type, the same SU-3 template, the same acceptable evidence, no high-risk indicator, no material contradiction, and no custom wording. Each case still receives its own audit record.

## SU-8. Underwriter-ordered comprehensive report

SU-8.1 An underwriter may order a comprehensive third-party background report on the
applicant and entity. This is an underwriter action, not an agent tool: the agent may
never order it, because VP-9.5/VP-9.6 spend discipline binds the agent, not the human.
SU-8.2 The cost of an SU-8 report sits outside the agent's verification budget and is
recorded in the audit trail as underwriter-ordered.
SU-8.3 The agent summarizes the report for the underwriter, most decision-relevant
findings first, and the full report remains attached and unaltered for verification.
A summary is an aid; the report is the record.
SU-8.4 An SU-8 report does not change gates, scores, or the recommendation on its own.
Findings in it are evidence for the underwriter's decision, which remains theirs.
