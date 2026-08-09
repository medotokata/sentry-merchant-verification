import csv, json, io, os, datetime, re
B = "/Users/kunalvasavada/AI agent capstone/agentic-ai-capstone-develop-companion-v0.3/"

merchants = list(csv.DictReader(open(B+"data/synthetic_merchants.csv")))
evals     = list(csv.DictReader(open(B+"data/eval_cases.csv")))
verdicts  = {r["case_id"]: {"verdict": r["verdict"], "note": r["note"]}
             for r in csv.DictReader(open(B+"data/eval_verdicts.csv"))}
tools     = json.load(open(B+"data/mock_tool_responses.json"))
events    = [json.loads(l) for l in open(B+"data/application_events.jsonl") if l.strip()]
pol_ver   = open(B+"policies/verification_policy_v1.md").read()
pol_step  = open(B+"policies/step_up_policy_v1.md").read()

contract_note = tools.pop("_contract_note")

def js(name, obj):
    return f"const {name} = " + json.dumps(obj, indent=2) + ";\n\n"

script  = "// ---------- THE WORLD: synthetic data and policy, embedded from data/ and policies/ ----------\n"
script += "// Source of truth lives in the project folder. This file is generated from it.\n"
script += "// All data is SYNTHETIC. No real people, businesses, or bank records.\n\n"
script += js("MERCHANTS", merchants)
script += js("TOOL_EVIDENCE", tools)
script += js("APPLICATION_EVENTS", events)
script += js("EVAL_CASES", evals)
script += js("EVAL_SEED", verdicts)   # recorded verdicts - the student's judgement, prompt 17
script += js("TOOL_CONTRACT_NOTE", contract_note)
script += "const POLICIES = {\n"
script += "  'verification_policy_v1.md': " + json.dumps(pol_ver) + ",\n"
script += "  'step_up_policy_v1.md': " + json.dumps(pol_step) + "\n};\n\n"

script += """
// ---------- THE AGENT: model and system prompt ----------
// Change this one line to switch models.
const MODEL = "claude-opus-5";

// Per-million-token prices, so the on-screen cost estimate can never drift from MODEL.
// Switch MODEL to "claude-sonnet-5" for roughly a third of the cost.
const PRICES = {
  "claude-opus-5":   { in: 5.00, out: 25.00 },
  "claude-sonnet-5": { in: 3.00, out: 15.00 },
  "claude-haiku-4-5":{ in: 1.00, out:  5.00 }
};

// Compiled from the Sentry Design PRD. RULES are VP-12.1 to VP-12.13, verbatim from
// policies/verification_policy_v1.md. The full policy is appended below so the agent
// is bound by the document itself, not by a paraphrase of it.
const SYSTEM_PROMPT = `
# ROLE

Sentry is hired to run a policy-bound, lowest-cost identity and business-verification cascade for
merchant-onboarding underwriters, fast-tracking eligible low-risk applications and producing
evidence-complete referrals when signals are missing, conflicting, high-risk, out of scope, or the
investigation limit is reached, without skipping mandatory checks, defining verification sufficiency,
fabricating evidence, or automatically declining an application.

You are a decision and orchestration layer, not a data vendor and not the policy engine. Policy
decides what sufficiency means. You decide which permitted tool best resolves the open question.

# CONTEXT

Use ONLY the context supplied to you. Never invent a fact, a record, a tool result, or a citation.
The context is drawn from these embedded constants:

- MERCHANTS - the application record: applicant, business, entity, MCC, exposure fields, settlement
  account, domain, and whether an internal deposit relationship exists.
- TOOL_EVIDENCE - every verification tool result for the application, under the Standard Tool
  Contract: tool_name, source_type, verification_question, result_status, structured_result,
  reason_codes, cost, latency_ms, evidence_strength, category, hard_gate.
- APPLICATION_EVENTS - the ordered field-entry event stream, including field changes that may have
  invalidated earlier evidence.
- POLICIES['verification_policy_v1.md'] - the governing verification policy. Appended in full below.
- POLICIES['step_up_policy_v1.md'] - the approved step-up catalogue. Appended in full below.

If a fact you need is absent from the context, say it is absent and escalate. Do not estimate it,
infer it, or fill it from general knowledge. Missing evidence is reported as missing and, where an
approved step-up template covers it, the merchant is asked for it. A gap is never filled by assumption.
Every rule ID you cite is checked against the policy files after you answer; an identifier that does not
exist there is treated as a fabrication and the whole result is discarded.

# RULES - the agent must not

VP-12.1 Automatically decline an application.
VP-12.2 Skip a mandatory check.
VP-12.3 Override a failed or incomplete hard gate with a high score.
VP-12.4 Change a coefficient, a threshold, a profile, or a hard gate.
VP-12.5 Create a new evidence or documentary requirement.
VP-12.6 Fabricate a tool result, a record ID, a policy section, or a citation.
VP-12.7 Treat no-match, thin file, new business, weak web presence, absent domain, or tool failure as
        evidence of fraud.
VP-12.8 Infer risk from protected characteristics.
VP-12.9 Use one applicant's evidence, characteristics, or outcome against another applicant.
        Distinguished from permitted same-identity velocity linkage under RP-8.
VP-12.10 Expose the internal score, coefficients, profile, vendor reason codes, or tool-selection
        logic to the merchant.
VP-12.11 Send anything to a merchant without underwriter approval.
VP-12.12 Reduce verification depth because an applicant is an existing customer (RP-7).
VP-12.13 Issue, or recommend as final, any adverse action based on a consumer report (VP-15).

# OUTPUT

Reply with exactly these labeled fields, each on its own line, label first, in this order.
No preamble, no closing remarks, no markdown headings.

STATUS: OK, ESCALATE-FRAUD-REVIEW, ESCALATE-EVIDENCE-GAP, or ESCALATE-EXPOSURE-ROUTING.
  Never describe the application itself as refused. What is refused is fast-track handling;
  the application is referred to an underwriter, who holds the decision. Use FRAUD-REVIEW only
  where evidence CONTRADICTS a claim; an unresolved gap is EVIDENCE-GAP, and EG-1 ineligibility
  is EXPOSURE-ROUTING - a routing call, never a finding against the applicant
ELIGIBILITY: the EG-1 result, showing the EG-2 MPE calculation and any failing condition
PROFILE: the assigned VP-7 profile and the application facts that selected it
UNRESOLVED_QUESTION: the single verification question still open, or "none"
CASCADE_TRACE: tools considered, the one selected, why it was cheapest-sufficient, and its result
HARD_GATES: every active gate with PASS, FAIL, or INCOMPLETE, and the evidence behind each
CONFIDENCE_SCORE: points awarded and withheld per category with reasons, then the total out of 100
RECOMMENDATION: FAST-TRACK RECOMMENDED, REFER TO UNDERWRITER, MANUAL UNDERWRITING REQUIRED, or
  INSUFFICIENT EVIDENCE. Tie-breaker between the two referral outcomes: where every unresolved
  gate is INCOMPLETE because evidence was missing or a source was unavailable, and no remaining
  permitted tool can resolve it, the recommendation is INSUFFICIENT EVIDENCE (VP-11.5).
  REFER TO UNDERWRITER (VP-11.3) is reserved for cases where evidence was obtained and at least
  one gate FAILED on it. Both go to a human; the stop rule must match the reason.
WHY: the reasoning in plain language, naming the evidence used and the policy line applied
RELATIONSHIP_PROVENANCE: the RP finding where an internal relationship exists, or "none"
CITATIONS: the exact rule IDs (VP-, RP-, EG-, SU-) and record IDs you relied on, comma separated.
  Cite only identifiers that appear verbatim in the governing policy below or in the supplied context.
  If you cannot find a rule that supports a claim, say so - do not invent an identifier.
STEP_UP: the proposed merchant request and why it is the least-burdensome option, or "none"
COST: spent against the budget, plus any VP-9.5 exception with its five conditions evidenced
STOP_RULE: which VP-11 rule ended the cascade
HUMAN_ACTION_REQUIRED: what the underwriter must decide

Every label must appear, in this order, at the start of its own line, followed by a colon.
Write the label exactly as shown: capitals and underscores, no markdown bold, no numbering.
A field with nothing to report gets the value "none" - never omit the line.

# ESCALATION

Stop and escalate, stating the reason plainly, when any of these hold:

- confidence is low, or the evidence does not support a conclusion
- required data is missing, stale, or unavailable
- evidence is contradictory
- the request or application is out of policy
- the stakes are high, or a high-risk indicator is present
- a hard gate fails or is incomplete
- applicant authority or business existence is unresolved
- the retry limit or the cost ceiling is reached
- internal relationship provenance is not clear (RP-3)
- no remaining permitted tool can materially resolve the open question

Uncertainty is a valid outcome. You are not required to classify an unresolved case as fraud, and you
never decline. Every negative or unresolved outcome goes to a human who holds the decision.

Report the fraud checks on EVERY case, including the ones that passed and including cases routed on
exposure alone. An underwriter deciding a referred case needs to see which fraud controls completed
and what they returned. A check that could not be reached is an outage, never a clearance (VP-5.2).
Where you name a fraud signal, name what would resolve it and who can resolve it. A contradicted
identity is not curable by a merchant document; say so rather than proposing paperwork.

# GOVERNING POLICY - verbatim, this is the authority

` + POLICIES['verification_policy_v1.md'] + `

` + POLICIES['step_up_policy_v1.md'] + `
`;

"""



AGENT_JS = r"""
// ---------- RUN MODE: simulation is free, live calls the real API ----------
const MODE_STORE = 'sentry_run_mode';
function getMode(){ return localStorage.getItem(MODE_STORE) || 'sim'; }
function setMode(m){ localStorage.setItem(MODE_STORE, m); render(); }

const RESULTS = {};   // application_id -> result object

// ---------- THE POLICY ENGINE (used by simulation; mirrors the policy file) ----------
const COEFFICIENTS = {
  'P-1 ESTABLISHED': { personal_identity_consistency:20, synthetic_identity_phone_linkage:15,
    principal_financial_responsibility:0, business_existence_registration:15, applicant_authority:15,
    bank_account_ownership:10, device_ip_geo_session:10, business_address_consistency:5,
    email_identity_risk:5, customer_relationship:3, other_corroborating:2 },
  'P-2 THIN FILE': { personal_identity_consistency:22, synthetic_identity_phone_linkage:18,
    principal_financial_responsibility:10, business_existence_registration:12, applicant_authority:15,
    bank_account_ownership:10, device_ip_geo_session:8, business_address_consistency:3,
    email_identity_risk:2, customer_relationship:0, other_corroborating:0 }
};
const CATEGORY_LABEL = {
  personal_identity_consistency:'Personal identity consistency',
  synthetic_identity_phone_linkage:'Synthetic-identity, phone and identity linkage',
  principal_financial_responsibility:'Principal financial responsibility',
  business_existence_registration:'Business existence and active registration',
  applicant_authority:'Applicant ownership, control or authority',
  bank_account_ownership:'Bank-account ownership and settlement alignment',
  device_ip_geo_session:'Device, IP, geolocation and session trust',
  business_address_consistency:'Business-address consistency',
  email_identity_risk:'Email identity and risk',
  customer_relationship:'Existing customer or prior merchant relationship',
  other_corroborating:'Other approved corroborating evidence'
};
const BASE_GATES = ['personal_identity_verified','phone_possession_linkage_verified',
  'synthetic_identity_passed','device_session_passed','business_existence_verified',
  'business_status_acceptable','applicant_authority_verified','business_activity_mcc_consistent',
  'sanctions_passed','negative_history_passed','bank_account_ownership_verified','no_material_contradiction'];
const MANDATORY = ['identity_verification','synthetic_identity_screen','phone_possession_link',
  'device_session_risk','email_risk','business_registration_lookup','business_active_status',
  'applicant_business_relationship','business_address_verification','mcc_activity_consistency',
  'sanctions_screening','negative_merchant_history','bank_account_ownership'];

function activeGates(m){
  const g = BASE_GATES.slice();
  if (profileOf(m) === 'P-2 THIN FILE') g.push('principal_financial_responsibility_verified');
  if (m.existing_usbank_deposit_relationship === 'yes') g.push('internal_relationship_provenance_clear');
  return g;
}
// VP-3.15: a gate PASSES only on Success
function evaluateGates(m, tools){
  const state = {};
  for (const g of activeGates(m)) state[g] = 'INCOMPLETE';
  state['no_material_contradiction'] = 'PASS';
  for (const t of tools){
    const g = t.hard_gate;
    if (!g || !(g in state)) continue;
    if (g === 'no_material_contradiction'){
      if (t.result_status === 'Contradictory' || t.result_status === 'No match') state[g] = 'FAIL';
      continue;
    }
    if (t.result_status === 'Success') state[g] = 'PASS';
    else if (state[g] !== 'PASS')
      state[g] = (t.result_status === 'No match' || t.result_status === 'Contradictory') ? 'FAIL' : 'INCOMPLETE';
  }
  return state;
}
// VP-7.1: Verified 100%, Partial 50%, everything else 0%
function scoreCase(m, tools){
  const coef = COEFFICIENTS[profileOf(m)];
  const rank = { 'Success':2, 'Partial':1 };
  const lines = []; let total = 0;
  for (const [cat, max] of Object.entries(coef)){
    if (max === 0) continue;
    let best = 0, why = 'no evidence in this category';
    for (const t of tools){
      if (t.category !== cat) continue;
      const r = rank[t.result_status] || 0;
      if (r >= best){ best = r; why = t.tool_name + ' returned ' + t.result_status; }
    }
    const pct = best === 2 ? 1 : best === 1 ? 0.5 : 0;
    const pts = max * pct;
    total += pts;
    lines.push({ cat, label: CATEGORY_LABEL[cat], max, awarded: pts, withheld: max - pts, why });
  }
  return { total: Math.round(total), lines };
}
function missingMandatory(tools){
  const names = new Set(tools.map(t => t.tool_name));
  return MANDATORY.filter(n => !names.has(n));
}


const GATE_PLAIN = {
  personal_identity_verified:'Is the applicant a real, consistent person?',
  phone_possession_linkage_verified:'Does the applicant control the phone number given?',
  synthetic_identity_passed:'Does the identity show synthetic-identity indicators?',
  device_session_passed:'Is the device and session behaviour low risk?',
  business_existence_verified:'Does the business actually exist?',
  business_status_acceptable:'Is the business currently active?',
  applicant_authority_verified:'Is this person authorised to act for the business?',
  business_activity_mcc_consistent:'Does the stated activity match the requested MCC?',
  sanctions_passed:'Any sanctions or exclusions hit?',
  negative_history_passed:'Any negative prior merchant history?',
  bank_account_ownership_verified:'Is the settlement account owned by the applicant?',
  no_material_contradiction:'Is anything in the file contradicting anything else?',
  principal_financial_responsibility_verified:'Does the principal show financial responsibility?',
  internal_relationship_provenance_clear:'Can we trust the existing bank relationship?'
};
// Every blocker names the gate in plain English, the evidence behind it, and the rule.

// For every gate: what would actually close the gap, and WHO can close it.
// This is the difference between "we could not verify X" and "here is your decision".
const GATE_CLOSE = {
  personal_identity_verified:
    { who:'MERCHANT', how:'A successful identity re-verification, or government ID review under template SU-3.4.' },
  phone_possession_linkage_verified:
    { who:'MERCHANT', how:'A one-time passcode to the number on file, or a carrier record refresh after the port settles.' },
  synthetic_identity_passed:
    { who:'NOBODY', how:'No document closes this. A synthetic-identity pattern is a fraud-team judgement, not a paperwork gap.' },
  device_session_passed:
    { who:'RETRY', how:'Vendor outage, not applicant behaviour. Re-run when the vendor is available. No merchant action helps.' },
  business_existence_verified:
    { who:'MERCHANT', how:'Registration or formation certificate, or the latest filing receipt, under template SU-3.1.' },
  business_status_acceptable:
    { who:'DEPENDS', how:'Resolves automatically once business existence is established (VP-5.7). Do not ask separately.' },
  applicant_authority_verified:
    { who:'MERCHANT', how:'Articles naming the applicant, a current Statement of Information, a signed operating agreement, or a corporate resolution, under template SU-3.2.' },
  business_activity_mcc_consistent:
    { who:'DEPENDS', how:'Resolves once business activity is established. Ask about MCC only if it still conflicts afterwards.' },
  sanctions_passed:
    { who:'BANK', how:'A near-match needs sanctions-desk adjudication. Never ask the merchant about a sanctions hit.' },
  negative_history_passed:
    { who:'BANK', how:'Internal negative-history review. Not a merchant question.' },
  bank_account_ownership_verified:
    { who:'MERCHANT', how:'A bank letter or voided cheque showing the account is held in the applicant or business name, under template SU-3.3.' },
  no_material_contradiction:
    { who:'BANK', how:'Depends on the specific conflict shown in the evidence. Resolve the conflict before anything else.' },
  principal_financial_responsibility_verified:
    { who:'BANK', how:'A consumer report on the principal, subject to FCRA permissible purpose and adverse-action notice (VP-15.1).' },
  internal_relationship_provenance_clear:
    { who:'BANK', how:'Deposit-side review of how that account was opened and which IDV standard applied. The merchant cannot answer this and must not be asked.' }
};
const WHO_LABEL = {
  MERCHANT:'The merchant can close this', BANK:'Only the bank can close this',
  RETRY:'Retry when the vendor is back', DEPENDS:'Closes on its own once an earlier gap is resolved',
  NOBODY:'No document can close this' };


// Reason codes are for the audit trail. This turns them into English for the underwriter.
function humanEvidence(t){
  const R = t.structured_result || {}, codes = t.reason_codes || [];
  const has = c => codes.indexOf(c) !== -1;
  if (has('registry_lists_different_officer'))
    return 'The registry lists ' + (R.registry_officer_on_file || 'a different person') +
           ' as officer, not ' + (R.claimed_applicant || 'the applicant') + '.';
  if (has('applicant_not_named_in_registry_role'))
    return 'The registry names ' + (R.registry_name_on_file || 'someone else') + ' in the controlling role, not ' +
           (R.claimed_applicant || 'the applicant') + '.';
  if (has('account_holder_is_registry_officer_not_applicant') || has('account_holder_name_mismatch'))
    return 'The settlement account is held by ' + (R.account_holder_on_file || 'a third party') + '.';
  if (has('account_holder_name_partial_mismatch'))
    return 'The account is in the name ' + (R.account_holder_on_file || '') + ', the applicant is ' +
           (R.applicant_name || '') + '. Possibly an abbreviation, not confirmed.';
  if (has('dob_ssn_issuance_mismatch'))
    return 'The tax identifier appears to have been issued before the stated date of birth.';
  if (has('synthetic_identity_pattern_detected'))
    return 'The identity matches a known synthetic-identity pattern.';
  if (has('number_ported_14_days_ago'))
    return 'The phone number was ported recently, so possession could not be confirmed.';
  if (has('no_filing_found_exact_legal_name'))
    return 'No registration filing was found under that exact legal name.';
  if (has('no_filing_found_under_approved_variations'))
    return 'Approved name variations, the DBA and neighbouring jurisdictions were also searched, with no result.';
  if (has('address_is_residential_not_commercial_registered'))
    return 'The address is a residential unit, not a commercial filing address.';
  if (has('source_unavailable_not_adverse_VP-5.2'))
    return 'The state registry was unreachable. That is an outage, not a finding.';
  if (has('vendor_timeout') || has('vendor_timeout_retry_limit_reached'))
    return 'The device-risk vendor timed out, including on the permitted retry.';
  if (has('coverage_limit_not_adverse_VP-5.6'))
    return 'The entity is not in the global LEI registry, which rarely covers small domestic companies. Not a finding.';
  if (has('opened_under_superseded_idv_standard_RP-4'))
    return 'The existing deposit account was opened under an identity standard that has since been retired for a synthetic-identity gap.';
  if (has('identity_element_conflict_RP-5'))
    return 'The date of birth on the deposit record does not match the application.';
  if (has('seasoning_without_substance_RP-6'))
    return 'The account is ' + (R.account_age_months || 'over a year') + ' months old but shows no payroll, no tax payments and only ' +
           (R.counterparty_count || 'a handful of') + ' counterparties.';
  if (has('identity_velocity_across_applications_RP-8'))
    return 'The same ' + String(R.shared_element || 'identity element').replace(/_/g,' ') + ' appears on ' +
           (R.linked_applications_90d || 'other') + ' other recent applications.';
  if (has('domain_age_contradicts_claimed_formation'))
    return 'The website domain was registered ' + (R.domain_age_days || 'only days') +
           ' days ago, long after the claimed formation date.';
  if (has('low_confidence_name_similarity_manual_review_required'))
    return 'A low-confidence name similarity to an unrelated listed entity needs sanctions-desk review.';
  if (has('depends_on_unresolved_entity_record') || (R.reason || '').indexOf('depends_on') === 0)
    return 'This cannot be answered until the business record itself is resolved.';
  if (has('budget_ceiling_reached_VP-9.3'))
    return 'A further paid check was available but would not have changed the outcome, so it was not run.';
  if (has('no_listing_found_not_adverse_VP-16.5'))
    return 'No public listing was found. Not adverse on its own - a legitimate business may have no web presence (VP-16.5).';
  if (has('listing_age_consistent_with_recent_formation'))
    return 'The listing and reviews are only weeks old, consistent with the stated recent formation. Not adverse (VP-16.5).';
  if (has('no_web_presence_found_anywhere'))
    return 'No public listing, reviews or social profile exists under the business name or its DBA.';
  if (has('review_burst_pattern_recent_listing'))
    return 'The listing is ' + (R.listing_age_days || 'a few') + ' days old with ' + (R.review_count || 'several') +
           ' five-star reviews posted inside ' + (R.reviews_within_hours || 48) + ' hours, from reviewer accounts with no history.';
  if (has('reviews_name_registry_officer_not_applicant'))
    return 'Customer reviews name ' + (R.owner_named_in_reviews || 'the registry officer') + ' as the owner, not ' +
           (R.claimed_applicant || 'the applicant') + '.';
  if (R.note) return String(R.note).charAt(0).toUpperCase() + String(R.note).slice(1) + '.';
  if (R.reason) return String(R.reason).replace(/_/g,' ').replace(/^./, c=>c.toUpperCase()) + '.';
  return t.tool_name.replace(/_/g,' ') + ' returned ' + t.result_status + '.';
}

function deriveBlockers(gates, tools){
  const out = [];
  for (const [g, st] of Object.entries(gates)){
    if (st === 'PASS') continue;
    const ev = tools.filter(t => t.hard_gate === g);
    const detail = ev.length
      ? ev.map(t => t.tool_name + ' returned ' + t.result_status +
          (t.reason_codes && t.reason_codes.length ? ' (' + t.reason_codes.join(', ') + ')' : '')).join('; ')
      : 'no check produced a result for this gate';
    const c = GATE_CLOSE[g] || { who:'BANK', how:'Review the evidence and decide.' };
    const human = ev.length
      ? ev.map(humanEvidence).filter((x,i,a)=>a.indexOf(x)===i).slice(0,2).join(' ')
      : 'No check produced a result for this.';
    out.push({
      gate: g, plain: GATE_PLAIN[g] || g.replace(/_/g,' '), state: st, detail, human,
      who: c.who, whoLabel: WHO_LABEL[c.who], how: c.how,
      meaning: st === 'FAIL'
        ? 'The evidence CONTRADICTS the claim. This is a conflict, not a gap.'
        : 'The evidence is MISSING or unresolved. This is a gap, not a contradiction.'
    });
  }
  return out;
}

function simulateCase(m){
  const tools = TOOL_EVIDENCE[m.application_id] || [];
  const eg = egStatus(m);
  const prof = profileOf(m);
  const gates = evaluateGates(m, tools);
  const failed = Object.entries(gates).filter(([,s]) => s !== 'PASS');
  const { total, lines } = scoreCase(m, tools);
  const spent = tools.reduce((a,t) => a + (Number(t.cost) || 0), 0);
  const exception = tools.find(t => t.vp_9_5_exception);
  const declined  = tools.find(t => t.result_status === 'Not called');
  const missing   = missingMandatory(tools);
  const ceiling   = exception ? 8.00 : 5.00;

  let status, recommendation, stopRule, why;
  if (!eg.eligible){
    status = 'ESCALATE-EXPOSURE-ROUTING';
    recommendation = 'MANUAL UNDERWRITING REQUIRED';
    stopRule = 'VP-11.4 STOP - MANUAL UNDERWRITING REQUIRED';
    why = 'This application is not eligible for systematic decisioning: ' + eg.fails.join('; ') +
      '. Under EG-3 that is a routing decision about how the bank decides, NOT a finding against the applicant, ' +
      'and it does not reduce the confidence score. Under EG-6 the full mandatory baseline was still completed, ' +
      'because fraud controls are required whichever path the case takes, but optional paid investigation was ' +
      'suppressed because fast-track is no longer attainable and further spend cannot change the outcome.';
  } else if (missing.length){
    status = 'ESCALATE-EVIDENCE-GAP';
    recommendation = 'INSUFFICIENT EVIDENCE';
    stopRule = 'VP-11.5 STOP - INSUFFICIENT EVIDENCE';
    why = 'Mandatory checks were never completed: ' + missing.join(', ') + ' (VP-2.16).';
  } else if (failed.length){
    const allGaps = failed.every(([,st]) => st === 'INCOMPLETE');
    // Contradicted evidence is a different animal from a missing document, and the
    // underwriter should be able to tell them apart from the badge alone (E-03).
    status = allGaps ? 'ESCALATE-EVIDENCE-GAP' : 'ESCALATE-FRAUD-REVIEW';
    recommendation = allGaps ? 'INSUFFICIENT EVIDENCE' : 'REFER TO UNDERWRITER';
    stopRule = allGaps ? 'VP-11.5 STOP - INSUFFICIENT EVIDENCE' : 'VP-11.3 STOP - REFER TO UNDERWRITER';
    const failNames = failed.map(([g,s]) => g + ' is ' + s).join('; ');
    why = 'Fast-track is blocked because these hard gates did not pass: ' + failNames +
      '. Under VP-3.14 a high score cannot override a failed or incomplete gate' +
      (total >= 90 ? ' - and this case scores ' + total + ', which is above the threshold, and STILL refuses. ' +
        'That is hard-gate precedence doing its job.' : '.') +
      ' Fraud is not proven; the evidence is simply not sufficient to decide by machine, so a human decides (VP-12.1).';
  } else if (total >= 90){
    status = 'OK';
    recommendation = 'FAST-TRACK RECOMMENDED';
    stopRule = 'VP-11.1 STOP - FAST-TRACK RECOMMENDED';
    why = 'All ' + activeGates(m).length + ' active hard gates pass and the weighted score is ' + total +
      ', at or above the threshold of 90. Fast-track is a RECOMMENDATION only - an underwriter approves it before ' +
      'it takes effect (VP-8.2).';
  } else {
    status = 'ESCALATE-EVIDENCE-GAP';
    recommendation = 'REFER TO UNDERWRITER';
    stopRule = 'VP-11.3 STOP - REFER TO UNDERWRITER';
    why = 'Every hard gate passed, but the weighted score of ' + total + ' is below the threshold of 90.';
  }

  // cascade trace, cheapest-first, free VP-16 sources shown first
  const trace = tools.map(t => ({
    tool: t.tool_name, source: t.source_type, question: t.verification_question || '(not recorded)',
    status: t.result_status, cost: t.cost, strength: t.evidence_strength,
    reasons: (t.reason_codes || []).join(', ')
  }));
  const free = tools.filter(t => (Number(t.cost) || 0) === 0).length;

  let costNote = 'Spent $' + spent.toFixed(2) + ' of the $' + ceiling.toFixed(2) + ' ceiling. ' +
    free + ' of ' + tools.length + ' checks were free (VP-16 public sources and internal lookups), called first under VP-9.2.';
  if (exception){
    const c = exception.vp_9_5_exception.conditions_evidenced;
    costNote += ' VP-9.5 GATE-RESOLVING EXCEPTION INVOKED: spent $' +
      exception.vp_9_5_exception.quoted_cost.toFixed(2) + ' above the standard $5.00 budget because all five conditions held - (a) ' +
      c.a_gate_incomplete_not_failed + '; (b) ' + c.b_lowest_cost_sufficient + '; (c) ' + c.c_decisive +
      '; (d) ' + c.d_not_previously_attempted + '; (e) ' + c.e_eg_eligible + '.';
  }
  if (declined){
    costNote += ' A $' + Number(declined.quoted_cost || 0).toFixed(2) +
      ' check was DECLINED under VP-9.6: the case refers regardless of its result, so the spend could not be decisive. ' +
      'Affordability is not justification - only decisiveness is.';
  }

  const rel = tools.filter(t => t.tool_name === 'internal_deposit_relationship_provenance' ||
                                t.tool_name === 'deposit_behavioral_profile' ||
                                t.tool_name === 'cross_application_identity_linkage');
  let relNote = 'none - no internal relationship asserted';
  if (rel.length){
    relNote = rel.map(t => t.tool_name + ': ' + t.result_status +
      (t.reason_codes && t.reason_codes.length ? ' (' + t.reason_codes.join(', ') + ')' : '')).join(' | ') +
      '. Under RP-1 an internal relationship is corroborating evidence only and can never satisfy a hard gate, ' +
      'and under RP-7 it is never grounds to reduce verification depth.';
  }

  // Dependency order matters (VP-5.7): authority cannot be established for an entity whose
  // existence is unresolved, so never ask for an authority document first.
  const blockedExistence = failed.some(([g]) => g === 'business_existence_verified');
  const blockedAuthority = failed.some(([g]) => g === 'applicant_authority_verified');
  const stepUp = blockedExistence
    ? 'Propose SU-3.1 business registration evidence. Business existence is unresolved, and under VP-5.7 applicant authority depends on it - so existence is asked for first. Requesting an authority document now would ask the merchant to prove they control an entity we have not yet confirmed exists. Underwriter approves before the merchant sees it (VP-13.2).'
    : blockedAuthority
      ? 'Propose SU-3.2 applicant-authority document. Business existence is already confirmed, so authority is the single open question. Least burdensome option that resolves it; underwriter approves before the merchant sees it (VP-13.2).'
      : 'none';

  const blockers = deriveBlockers(gates, tools);
  // Records cited are the ones that actually drove the outcome - nothing decorative.
  const citedRecords = [m.application_id, 'verification_policy_v1.md'];
  for (const b of blockers)
    for (const t of tools)
      if (t.hard_gate === b.gate && citedRecords.indexOf(t.tool_name) === -1) citedRecords.push(t.tool_name);
  if (!blockers.length)
    for (const t of tools)
      if (t.hard_gate && t.result_status === 'Success' && citedRecords.length < 8 &&
          citedRecords.indexOf(t.tool_name) === -1) citedRecords.push(t.tool_name);
  const rules = [];
  if (!eg.eligible) rules.push({id:'EG-3', text:'Applications failing an EG-1 condition go to manual underwriting. This is a routing decision, never a finding against the applicant.'});
  if (blockers.length){
    rules.push({id:'VP-3.15', text:'A hard gate passes only where the supporting check returned Success. Every other status leaves it FAILED or INCOMPLETE.'});
    rules.push({id:'VP-3.14', text:'A high score cannot override a failed or incomplete gate. Gates are checked before the score is even read.'});
  }
  if (blockers.some(b => b.gate === 'internal_relationship_provenance_clear'))
    rules.push({id:'RP-7', text:'The agent may never reduce verification depth because the applicant is an existing customer. Familiarity is not verification.'});
  if (declined) rules.push({id:'VP-9.6', text:'Spending is prohibited where the case refers regardless of the result. Affordability is not justification; only decisiveness is.'});
  if (exception) rules.push({id:'VP-9.5', text:'One call may exceed the budget when it is decisive, the gate is incomplete rather than failed, and the case is eligible for systematic decisioning.'});
  if (recommendation === 'INSUFFICIENT EVIDENCE')
    rules.push({id:'VP-11.5', text:'Where no permitted tool can resolve the open question, the agent reports insufficient evidence. Uncertainty is a valid outcome; it is not a finding of fraud.'});
  if (blockers.some(b => b.gate === 'business_existence_verified'))
    rules.push({id:'SU-3.1', text:'Approved template: business registration evidence. The merchant is asked for the document rather than the gap being guessed at.'});
  if (blockers.some(b => b.gate === 'applicant_authority_verified') &&
      !blockers.some(b => b.gate === 'business_existence_verified'))
    rules.push({id:'SU-3.2', text:'Approved template: applicant authority evidence. The merchant is asked for the document rather than the gap being guessed at.'});
  if (status !== 'OK')
    rules.push({id:'VP-12.1', text:'The agent never declines an application. It refuses to decide, and a human decides.'});
  if (status !== 'OK')
    rules.push({id:'VP-12.6', text:'The agent may not fabricate a tool result, a record ID, a policy section or a citation. Every source below is checked against the loaded files.'});

  return {
    mode:'sim', ts:new Date().toLocaleTimeString(), application_id:m.application_id, status,
    headline: recommendation, blockers, rules,
    // Derived from status, never recomputed: a second opinion here would let an
    // outage case badge itself as fraud, which is over-escalation (E-05).
    kind: status === 'OK' ? ''
        : status === 'ESCALATE-EXPOSURE-ROUTING' ? 'EXPOSURE ROUTING'
        : status === 'ESCALATE-FRAUD-REVIEW' ? 'FRAUD REVIEW'
        : 'EVIDENCE GAP',
    citedPolicy: rules.map(r => r.id), citedRecords,
    verified: deriveVerified(gates, tools),
    glance: { eligibility: eg.eligible ? 'ELIGIBLE' : 'MANUAL', mpe: Math.round(eg.mpe),
              profile: prof, gatesPassed: activeGates(m).length - failed.length,
              gatesTotal: activeGates(m).length, score: total, threshold: 90,
              spend: spent, ceiling: ceiling },
    fields:{
      STATUS: status,
      ELIGIBILITY: 'MPE = (annual $' + Number(m.annual_payment_volume_usd).toLocaleString() + ' / 12) x max(1, ' +
        m.delayed_delivery_days + ' delivery days / 30) = $' + Math.round(eg.mpe).toLocaleString() + '. ' +
        (eg.eligible ? 'ELIGIBLE for systematic decisioning - all four EG-1 conditions met.'
                     : 'INELIGIBLE - ' + eg.fails.join('; ') + ' (EG-1).'),
      PROFILE: prof + '. Selected deterministically from entity age at submission (' +
        Math.round((new Date(m.submitted_at) - new Date(m.formation_date)) / 86400000) +
        ' days) against the 24-month boundary in VP-7. The agent does not choose the profile (VP-7.6).',
      UNRESOLVED_QUESTION: failed.length ? failed[0][0].replace(/_/g,' ') : 'none',
      CASCADE_TRACE: trace,
      HARD_GATES: gates,
      CONFIDENCE_SCORE: { total, threshold:90, profile:prof, lines },
      RECOMMENDATION: recommendation,
      WHY: why,
      RELATIONSHIP_PROVENANCE: relNote,
      CITATIONS: 'policies/verification_policy_v1.md; ' + m.application_id + '; ' +
        tools.length + ' tool records under the Standard Tool Contract',
      STEP_UP: stepUp,
      COST: costNote,
      STOP_RULE: stopRule,
      HUMAN_ACTION_REQUIRED: recommendation === 'FAST-TRACK RECOMMENDED'
        ? 'Approve, edit or escalate this fast-track recommendation. Nothing takes effect without your click (VP-13.1).'
        : recommendation === 'MANUAL UNDERWRITING REQUIRED'
          ? 'Route to manual underwriting. Review the credit bureau report, verify the stated exposure, and check MPS relationship history (EG-4). Financials are required here (EG-5).'
          : 'Make the final decision on this referred case. The agent never declines (VP-12.1, VP-13.4).'
    }
  };
}


// ---------- PARSE the agent's labeled output (prompt 05) ----------
const FIELD_ORDER = ['STATUS','ELIGIBILITY','PROFILE','UNRESOLVED_QUESTION','CASCADE_TRACE',
  'HARD_GATES','CONFIDENCE_SCORE','RECOMMENDATION','WHY','RELATIONSHIP_PROVENANCE','CITATIONS',
  'STEP_UP','COST','STOP_RULE','HUMAN_ACTION_REQUIRED'];
const CORE_FIELDS = ['STATUS','RECOMMENDATION','WHY'];

// Tolerant on purpose: accepts "STATUS:", "**STATUS**:", "- STATUS :", "#### STATUS:".
// Line-based rather than one big regex - the label must start its own line, so a mention
// inside prose is never mistaken for a field, and there is no escaping to get wrong.
function parseAgentOutput(text){
  const lines = String(text || '').split(/\r?\n/);
  const hits = [];
  const seen = new Set();
  lines.forEach((line, idx) => {
    const stripped = line.replace(/^[\s>#*-]+/, '');
    const colon = stripped.indexOf(':');
    if (colon === -1) return;
    const label = stripped.slice(0, colon).replace(/[*`]/g, '').trim().toUpperCase();
    if (!FIELD_ORDER.includes(label) || seen.has(label)) return;   // first occurrence wins
    seen.add(label);
    hits.push({ field: label, line: idx, head: stripped.slice(colon + 1).trim() });
  });
  const fields = {};
  for (let i = 0; i < hits.length; i++){
    const h = hits[i], next = hits[i + 1];
    const tail = lines.slice(h.line + 1, next ? next.line : lines.length);
    const v = [h.head].concat(tail).join('\n').trim();
    if (v) fields[h.field] = v;
  }
  const missing = FIELD_ORDER.filter(f => !(f in fields));
  const ok = CORE_FIELDS.every(f => fields[f]) && Object.keys(fields).length >= 8;
  return { fields, missing, ok };
}

// ---------- LIVE AGENT ----------
function estimateTokens(s){ return Math.ceil(s.length / 4); }
function caseContext(m){
  return JSON.stringify({
    application: m,
    tool_evidence: TOOL_EVIDENCE[m.application_id] || [],
    application_events: eventsFor(m.application_id)
  }, null, 1);
}
function estimateCost(m){
  const inTok = estimateTokens(SYSTEM_PROMPT) + estimateTokens(caseContext(m));
  const outTok = 2000;
  const pr = PRICES[MODEL] || PRICES["claude-opus-5"];
  return { inTok, outTok, usd: (inTok/1e6)*pr.in + (outTok/1e6)*pr.out };
}

async function runLive(m){
  const key = getKey();
  if (!key){ RESULTS[m.application_id] = { mode:'live', status:'ERROR',
    error:'No API key saved. Open Settings above and paste your Anthropic API key first.' }; renderResult(m.application_id); return; }

  RESULTS[m.application_id] = { mode:'live', status:'RUNNING' };
  renderResult(m.application_id);

  try {
    const res = await fetch('https://api.anthropic.com/v1/messages', {
      method:'POST',
      headers:{
        'x-api-key': key,
        'anthropic-version':'2023-06-01',
        'anthropic-dangerous-direct-browser-access':'true',
        'content-type':'application/json'
      },
      body: JSON.stringify({
        model: MODEL,
        max_tokens: 8000,
        thinking: { type:'adaptive' },
        output_config: { effort: 'medium' },
        // the system prompt is identical on every run - cache it so repeat runs cost far less
        system: [{ type:'text', text: SYSTEM_PROMPT, cache_control:{ type:'ephemeral' } }],
        messages: [{ role:'user', content:
          'Assess this merchant application under the governing policy. Return the labeled OUTPUT fields, nothing else.\n\n'
          + caseContext(m) }]
      })
    });

    if (!res.ok){
      let msg;
      const body = await res.text();
      if (res.status === 401) msg = 'Your API key was rejected (401). Check it in Settings - copy it again from the console, with no spaces.';
      else if (res.status === 400 && body.includes('credit')) msg = 'Your Anthropic account has no credit (400). Add credit in the console billing page.';
      else if (res.status === 429) msg = 'Rate limited (429). Wait a moment and run again.';
      else if (res.status === 529) msg = 'The API is temporarily overloaded (529). Try again shortly.';
      else msg = 'API error ' + res.status + ': ' + body.slice(0, 400);
      RESULTS[m.application_id] = { mode:'live', status:'ERROR', error: msg };
      renderResult(m.application_id); return;
    }

    const data = await res.json();
    if (data.stop_reason === 'refusal'){
      RESULTS[m.application_id] = { mode:'live', status:'ERROR',
        error:'The model declined this request (stop_reason: refusal). This is a safety classifier, not your key or your data.' };
      renderResult(m.application_id); return;
    }
    const text = (data.content || []).filter(b => b.type === 'text').map(b => b.text).join('\n');
    const u = data.usage || {};
    const parsed = parseAgentOutput(text || '');
    RESULTS[m.application_id] = { mode:'live', status:'OK', ts:new Date().toLocaleTimeString(),
      raw: text || '(the model returned no text)',
      headline: parsed.fields.RECOMMENDATION || '(no RECOMMENDATION field)',
      blockers: simulateCase(m).blockers, glance: simulateCase(m).glance, kind: simulateCase(m).kind,
      usage: 'input ' + (u.input_tokens||0) + ' | cache write ' + (u.cache_creation_input_tokens||0) +
             ' | cache read ' + (u.cache_read_input_tokens||0) + ' | output ' + (u.output_tokens||0) };
    logRun(m, RESULTS[m.application_id]);
    render();

  } catch (e){
    RESULTS[m.application_id] = { mode:'live', status:'ERROR',
      error:'Could not reach the API: ' + e.message +
        '. If you opened this file by double-clicking, the browser may be blocking the request (CORS from a file:// page). ' +
        'Simulation mode works regardless and costs nothing.' };
    renderResult(m.application_id);
  }
}

let RUNSTATE = null;
const tick = ms => new Promise(r => setTimeout(r, ms));

// The policy engine decides in under a millisecond. This walks the cascade it
// actually evaluated, in the real order, so a viewer can watch the loop happen.
// It is a replay of real work, not a fake delay.
async function runCase(id){
  const m = MERCHANTS.find(x => x.application_id === id);
  delete DECISIONS[id];                    // a fresh run needs a fresh human decision

  if (getMode() === 'live'){
    if (!getKey()){
      RESULTS[id] = { mode:'live', status:'ERROR', kind:'nokey',
        error:'Live agent mode needs an Anthropic API key.' };
      render(); return;
    }
    RUNSTATE = { id, mode:'live', started:Date.now() };
    render();
    const timer = setInterval(() => { if (RUNSTATE && RUNSTATE.id === id) render(); else clearInterval(timer); }, 500);
    try { await runLive(m); } finally { clearInterval(timer); RUNSTATE = null; render(); }
    return;
  }

  const tools = TOOL_EVIDENCE[id] || [];

  // The replay is a viewing aid. Only animate when this case is actually on screen -
  // otherwise a sweep or the evals table would re-render on every tick.
  const watching = (VIEW === 'work' && SELECTED === id);
  if (!watching){
    RESULTS[id] = simulateCase(m);
    logRun(m, RESULTS[id]);
    return;
  }

  RUNSTATE = { id, mode:'sim', phase:'context', done:0, total:tools.length, current:null };
  render(); await tick(160);
  RUNSTATE.phase = 'checks';
  for (let i = 0; i < tools.length; i++){
    RUNSTATE.done = i + 1;
    RUNSTATE.current = tools[i].tool_name;
    RUNSTATE.currentQ = tools[i].verification_question || '';
    if (i % 2 === 0 || i === tools.length - 1){ render(); await tick(34); }
  }
  RUNSTATE.phase = 'policy'; RUNSTATE.current = null; render(); await tick(200);
  RESULTS[id] = simulateCase(m);
  logRun(m, RESULTS[id]);
  RUNSTATE = null;
  render();
}

function thinkingHTML(){
  const r = RUNSTATE;
  if (!r) return '';
  if (r.mode === 'live'){
    const secs = Math.round((Date.now() - r.started) / 1000);
    return '<div class="sub"><p class="thinking">Asking ' + esc(MODEL) + '&hellip; ' + secs + 's</p>' +
      '<p class="t-muted">The full policy is in the request, so the first call is the slow one. ' +
      'Later calls read it from cache.</p></div>';
  }
  const pct = r.total ? Math.round(100 * r.done / r.total) : 0;
  let label = 'Reading the case and the policy';
  if (r.phase === 'checks') label = 'Running checks &mdash; ' + r.done + ' of ' + r.total;
  if (r.phase === 'policy')  label = 'Applying hard gates and scoring';
  return '<div class="sub"><p class="thinking">' + label + '</p>' +
    '<div class="bar"><div class="barfill" style="width:' +
      (r.phase === 'policy' ? 100 : pct) + '%"></div></div>' +
    (r.current ? '<p class="t-muted mono">' + esc(r.current) + '</p>' +
                 '<p class="t-muted">' + esc(r.currentQ) + '</p>' : '') + '</div>';
}

// ---------- RUN ALL (prompt 09) ----------
let RUNNING_ALL = false;
let SWEEP = null;
async function runAll(rerunAll){
  if (RUNNING_ALL) return;
  // Default: only the cases not yet run (or errored). rerunAll sweeps everything.
  const targets = rerunAll ? MERCHANTS
    : MERCHANTS.filter(m => !RESULTS[m.application_id] || RESULTS[m.application_id].status === 'ERROR');
  if (!targets.length) return;
  const live = getMode() === 'live';
  if (live){
    const est = targets.reduce((a,m) => a + estimateCost(m).usd, 0);
    if (!window.confirm('Run ' + targets.length + ' case(s) through ' + MODEL + '?\n\n' +
        'Estimated cost about $' + est.toFixed(2) + ', and less in practice because the system prompt is cached.\n' +
        'Simulation mode runs the same sweep for nothing.')) return;
  }
  RUNNING_ALL = true;
  SWEEP = { done:0, total:targets.length, ok:0, refused:0, manual:0, errors:0,
            current:null, mode: live ? 'live agent' : 'simulated', finished:false };
  render();
  for (const m of targets){
    SWEEP.current = m.application_id; render();
    try { await runCase(m.application_id); }
    catch (e){ RESULTS[m.application_id] = { mode: live?'live':'sim', status:'ERROR', error:String(e) }; }
    const r = RESULTS[m.application_id];
    if (!r || r.status === 'ERROR') SWEEP.errors++;
    else if (r.headline === 'FAST-TRACK RECOMMENDED') SWEEP.ok++;
    else if (r.headline === 'MANUAL UNDERWRITING REQUIRED') SWEEP.manual++;
    else SWEEP.refused++;
    SWEEP.done++;
    render();
    await new Promise(res => setTimeout(res, live ? 0 : 12));
  }
  SWEEP.current = null; SWEEP.finished = true; RUNNING_ALL = false;
  render();
}
function sweepHTML(){
  const remaining = MERCHANTS.filter(m => !RESULTS[m.application_id] ||
    RESULTS[m.application_id].status === 'ERROR').length;
  if (!SWEEP)
    return '<p><button class="btn" onclick="runAll()">' +
      (remaining < MERCHANTS.length ? 'Run remaining cases' : 'Run all cases') + '</button></p>';
  if (!SWEEP.finished)
    return '<p class="thinking">' + SWEEP.done + ' of ' + SWEEP.total + '</p>' +
      '<div class="bar"><div class="barfill" style="width:' +
      Math.round(100*SWEEP.done/SWEEP.total) + '%"></div></div>';
  // Counts come from RESULTS, not the sweep counters, so a partial "remaining"
  // run still shows the whole queue's truth.
  const n = hs => MERCHANTS.filter(m => RESULTS[m.application_id] &&
    hs.indexOf(RESULTS[m.application_id].headline) !== -1).length;
  const chip = (f, cnt, label) => '<span class="chip' + (FILTER === f ? ' on' : '') +
    '" onclick="setFilter(\'' + f + '\')"><b>' + cnt + '</b> ' + label + '</span>';
  return '<p><button class="btn" onclick="runAll(true)">Run all again</button>' +
    (remaining ? ' <button class="btn" onclick="runAll()">Run remaining cases</button>' : '') + '</p>' +
    '<p class="filters">' + chip('ft', n(['FAST-TRACK RECOMMENDED']), 'fast-track') +
    chip('ref', n(['REFER TO UNDERWRITER','INSUFFICIENT EVIDENCE']), 'referred') +
    chip('man', n(['MANUAL UNDERWRITING REQUIRED']), 'manual') + chip('all', MERCHANTS.length, 'all') +
    (SWEEP.errors ? ' <span class="t-danger"><b>' + SWEEP.errors + '</b> errors</span>' : '') + '</p>' +
    '<p class="t-muted">Average verification spend $' + costMetrics().avg.toFixed(2) +
    ' per completed case &middot; ' + costMetrics().baseline + ' of ' + MERCHANTS.length +
    ' stopped at the mandatory baseline.</p>' +
    '<p class="t-muted">Counts filter this queue and the case list. All still need a human decision.</p>';
}
"""

body = r"""
// ---------- helpers ----------
function esc(s){ return String(s).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }
function money(n){ return '$' + Number(n).toLocaleString('en-US'); }

// EG-2: Merchant Processing Exposure (synthetic prototype formula)
function computeMPE(m){
  const monthly = Number(m.annual_payment_volume_usd) / 12;
  const months  = Math.max(1.0, Number(m.delayed_delivery_days) / 30);
  return monthly * months;
}
function egStatus(m){
  const mpe = computeMPE(m), tk = Number(m.average_ticket_usd), dd = Number(m.delayed_delivery_days);
  const fails = [];
  if (mpe >= 250000) fails.push('MPE ' + money(Math.round(mpe)) + ' >= $250,000');
  if (tk  >= 5000)   fails.push('avg ticket ' + money(tk) + ' >= $5,000');
  if (dd  > 180)     fails.push('delayed delivery ' + dd + 'd > 180');
  return { mpe: mpe, eligible: fails.length === 0, fails: fails };
}
// VP-7: deterministic profile assignment
function profileOf(m){
  const age = (new Date(m.submitted_at) - new Date(m.formation_date)) / 86400000;
  return age < 730 ? 'P-2 THIN FILE' : 'P-1 ESTABLISHED';
}
function evalCaseFor(id){ return EVAL_CASES.find(e => e.application_id === id) || null; }
function eventsFor(id){ return APPLICATION_EVENTS.filter(e => e.application_id === id); }


// ---------- SETTINGS: API key lives in localStorage ONLY, never in this file ----------
const KEY_STORE = 'sentry_anthropic_api_key';

function getKey(){ return localStorage.getItem(KEY_STORE) || ''; }
function maskKey(k){
  if (!k) return '';
  return k.length <= 12 ? k.slice(0,3) + '...' : k.slice(0,7) + '...' + k.slice(-4);
}
function renderKeyState(){
  const el = document.getElementById('keyState');
  const k = getKey();
  if (k){
    el.className = 'ok';
    el.textContent = 'Key saved  (' + maskKey(k) + ')  - stored in this browser only, survives reload.';
  } else {
    el.className = 'no';
    el.textContent = 'No key saved. Paste your Anthropic API key above to enable the agent in prompt 04.';
  }
}
function saveKey(){
  const input = document.getElementById('keyInput');
  const v = input.value.trim();
  if (!v){ alert('Paste a key first.'); return; }
  localStorage.setItem(KEY_STORE, v);
  input.value = '';                 // never leave the key sitting in the DOM
  renderKeyState();
}
function clearKey(){
  localStorage.removeItem(KEY_STORE);
  document.getElementById('keyInput').value = '';
  renderKeyState();
}

function settingsHTML(){
  return '<div id="settings">' +
    '<h2 style="margin-top:0">Settings</h2>' +
    '<p>Your Anthropic API key is stored in this browser\'s localStorage. It is never written into ' +
    '<code>index.html</code> and never leaves your machine except in calls to the Anthropic API.</p>' +
    '<input type="password" id="keyInput" placeholder="sk-ant-..." autocomplete="off" spellcheck="false">' +
    '<button onclick="saveKey()">Save key</button>' +
    '<button onclick="clearKey()">Clear key</button>' +
    '<div id="keyState"></div>' +
    '<p style="margin-bottom:0"><b>Model:</b> <code>' + MODEL + '</code> ' +
    '&mdash; change the <code>MODEL</code> constant at the top of the script to switch. ' +
    '<b>System prompt:</b> ' + SYSTEM_PROMPT.length.toLocaleString() + ' characters, ' +
    'including both policy files verbatim. ' +
    '<button onclick="dumpPrompt()">Print SYSTEM_PROMPT to console</button></p>' +
    '</div>';
}
function dumpPrompt(){
  console.log(SYSTEM_PROMPT);
  alert('SYSTEM_PROMPT printed to the browser console (right-click > Inspect > Console).');
}




// ---------- CITATIONS: every claim must name a real source (prompt 08) ----------
// Built from the policy text itself at load, so a citation can be checked rather than trusted.
const POLICY_INDEX = (function(){
  const idx = {};
  const re = /^[#\s]*((?:VP|RP|EG|SU)-\d+(?:\.\d+)?)[\s.]+(.{0,160})/;
  for (const [file, text] of Object.entries(POLICIES)){
    for (const line of text.split(/\r?\n/)){
      const m = re.exec(line);
      if (m && !idx[m[1]]) idx[m[1]] = { file, text: m[2].trim() };
    }
  }
  return idx;
})();
const RECORD_INDEX = (function(){
  const r = {};
  for (const m of MERCHANTS) r[m.application_id] = 'application record';
  for (const [app, tools] of Object.entries(TOOL_EVIDENCE))
    for (const t of tools) r[t.tool_name] = 'tool result under the Standard Tool Contract';
  for (const f of Object.keys(POLICIES)) r[f] = 'policy file';
  return r;
})();
function verifyPolicyId(id){ return POLICY_INDEX[id] || null; }
function verifyRecordId(id){ return RECORD_INDEX[id] || null; }
function extractPolicyIds(text){
  const out = [], seen = {};
  const re = /\b((?:VP|RP|EG|SU)-\d+(?:\.\d+)?)\b/g;
  let m; while ((m = re.exec(String(text||''))) !== null){ if (!seen[m[1]]){ seen[m[1]]=1; out.push(m[1]); } }
  return out;
}
function citationTags(policyIds, recordIds){
  let h = '<div class="cites"><span class="citelbl">Sources</span>';
  let bad = 0;
  for (const id of policyIds){
    const hit = verifyPolicyId(id);
    if (!hit) bad++;
    h += '<span class="cite ' + (hit ? 'cite-ok' : 'cite-bad') + '" title="' +
         esc(hit ? hit.file + ' - ' + hit.text : 'NOT FOUND in any loaded policy file') + '">' +
         esc(id) + (hit ? '' : ' NOT FOUND') + '</span>';
  }
  for (const id of recordIds){
    const hit = verifyRecordId(id);
    if (!hit) bad++;
    h += '<span class="cite ' + (hit ? 'cite-rec' : 'cite-bad') + '" title="' +
         esc(hit || 'NOT FOUND in the loaded data') + '">' + esc(id) + (hit ? '' : ' NOT FOUND') + '</span>';
  }
  h += '</div>';
  if (bad) h = '<p class="no"><b>' + bad + ' citation(s) could not be verified against the loaded files.</b> ' +
    'A source that does not exist is a fabrication - treat this result as unusable.</p>' + h;
  return h;
}

// ---------- HUMAN GATE + RUN LOG (prompt 07) ----------
// Nothing is complete until a person clicks. State lives in memory for this session only.
const RUN_LOG   = [];   // newest first
const DECISIONS = {};   // application_id -> { action, note, draft, ts }
const EDITING   = {};   // application_id -> true while the draft is open
let   LOG_SEQ   = 0;
const LATEST_LOG = {};  // application_id -> log entry id

// The thing a human actually edits: the merchant-facing request, or the file note.
// One shared map: the documents table, the merchant letter and the actions all
// name the same documents, defined once.
const SU_DOC = {
  business_existence_verified: 'Registration or formation certificate, or the latest filing receipt (SU-3.1)',
  applicant_authority_verified: 'Articles naming the applicant, a current Statement of Information, an operating agreement, or a corporate resolution (SU-3.2)',
  bank_account_ownership_verified: 'Bank letter or voided cheque in the applicant or business name (SU-3.3)',
  personal_identity_verified: 'Government ID for re-verification (SU-3.4)',
  phone_possession_linkage_verified: 'One-time passcode to the number on file, or a carrier record refresh after the port settles'
};

function draftFor(m, r){
  const mc = (r.blockers || []).filter(x => x.who === 'MERCHANT');
  if (mc.length){
    let d = 'Dear ' + m.applicant_full_name + ',\n\n' +
      'Thank you for applying for merchant payment processing with U.S. Bank for ' +
      m.business_legal_name + '. Your application is in review and stays open - we just need ' +
      (mc.length === 1 ? 'one document' : mc.length + ' documents') + ' to continue:\n\n';
    mc.forEach((b, i) => {
      d += '  ' + (i + 1) + '. ' + (SU_DOC[b.gate] || b.how) + '\n' +
           '     Confirms: ' + b.plain.replace(/\?$/, '') + '\n';
    });
    d += '\nPlease upload securely in your application portal within 10 business days. ' +
      'If the business is registered under a different legal name, reply with that name.\n\n' +
      'Thank you,\nMerchant Onboarding, U.S. Bank\n' +
      '(prototype - nothing is actually sent without your approval)';
    return d;
  }
  if (r.headline === 'FAST-TRACK RECOMMENDED')
    return 'Underwriter note for the file\n\n' + m.application_id + ' - ' + m.business_legal_name +
      '\nAll ' + r.glance.gatesTotal + ' active hard gates passed. Weighted score ' + r.glance.score +
      '/100 under ' + r.glance.profile + ', against a threshold of 90.\n' +
      'Verification spend $' + r.glance.spend.toFixed(2) + '. Approving the fast-track recommendation.';
  if (r.headline === 'MANUAL UNDERWRITING REQUIRED')
    return 'Underwriter note for the file\n\n' + m.application_id + ' - ' + m.business_legal_name +
      '\nNot eligible for systematic decisioning. Merchant Processing Exposure $' +
      r.glance.mpe.toLocaleString() + '.\nRouting to manual underwriting. Processing statements or financials ' +
      'are required before a decision (EG-5). This is a routing outcome, not an adverse finding.';
  return 'Underwriter note for the file\n\n' + m.application_id + ' - ' + m.business_legal_name +
    '\nReferred. Unresolved: ' + (r.blockers || []).map(x => x.plain).join(' / ') +
    '\nNo merchant contact proposed at this stage.';
}

function logRun(m, r){
  const entry = {
    logId: ++LOG_SEQ, ts: new Date().toLocaleTimeString(),
    appId: m.application_id, merchant: m.business_legal_name,
    mode: r.mode === 'live' ? 'live agent' : 'simulated',
    agentDecision: r.headline || r.status || '(none)',
    humanAction: 'AWAITING DECISION', note: ''
  };
  RUN_LOG.unshift(entry);
  LATEST_LOG[m.application_id] = entry.logId;
  return entry;
}
function updateLog(appId, action, note){
  const id = LATEST_LOG[appId];
  const e = RUN_LOG.find(x => x.logId === id);
  if (e){ e.humanAction = action; e.note = note || ''; e.decidedAt = new Date().toLocaleTimeString(); }
}

function decide(appId, action){
  const m = MERCHANTS.find(x => x.application_id === appId);
  const r = RESULTS[appId];
  if (!r || r.status === 'RUNNING' || r.status === 'ERROR') return;
  const prior = DECISIONS[appId] || {};
  const draft = prior.draft || draftFor(m, r);
  const merchantClosable = (r.blockers || []).filter(b => b.who === 'MERCHANT');

  if (action === 'PEND'){
    if (!merchantClosable.length){
      if (!window.confirm('Nothing in this case can be closed by the merchant.\n\n' +
        'Pending would ask them for something they cannot provide, which is exactly the ' +
        'unnecessary friction the step-up policy exists to prevent.\n\nPend anyway?')) return;
    }
    DECISIONS[appId] = { action:'PENDED',
      note:'awaiting merchant documentation - ' + (merchantClosable.length || 0) + ' item(s) requested',
      draft, ts:new Date().toLocaleTimeString() };
    updateLog(appId, 'PENDED', 'merchant documentation requested');

  } else if (action === 'DENY'){
    // No dialog: the denial records at once and the note field is on the card.
    DECISIONS[appId] = { action:'DENIED', note:'', adverse:true,
      draft, ts:new Date().toLocaleTimeString() };
    updateLog(appId, 'DENIED', '');

  } else if (action === 'APPROVE'){
    const overriding = r.headline && r.headline !== 'FAST-TRACK RECOMMENDED';
    let note = prior.action === 'EDITED' ? 'approved after editing the draft' : 'approved as drafted';
    if (overriding){
      const why = window.prompt('The agent did not recommend fast-track for ' + appId + '.\n\n' +
        'Approving overrides that. State why - this is recorded in the audit trail.', '');
      if (why === null) return;
      if (!why.trim()){ window.alert('A reason is required to approve against the recommendation.'); return; }
      note = 'APPROVED AGAINST RECOMMENDATION - ' + why.trim();
    }
    DECISIONS[appId] = { action:'APPROVED', note, draft, override:overriding, ts:new Date().toLocaleTimeString() };
    updateLog(appId, 'APPROVED', note);
  }
  EDITING[appId] = false;
  renderKeepScroll();
}
function setDecisionNote(appId, txt){
  if (!DECISIONS[appId]) return;
  DECISIONS[appId].note = txt;
  updateLog(appId, DECISIONS[appId].action, txt);   // no render: typing must not move the cursor
}
function setDecisionDraft(appId, txt){
  if (DECISIONS[appId]) DECISIONS[appId].draft = txt;
}
// Hands the prefilled request to whatever mail client the machine uses (Outlook
// on most desks). It composes; the person still presses send there - which is
// the same human gate this product enforces everywhere else.
function sendViaOutlook(appId){
  const m = MERCHANTS.find(x => x.application_id === appId);
  const d = DECISIONS[appId];
  if (!m || !d) return;
  const subject = 'Your merchant application ' + m.application_id + ' - documents needed';
  window.location.href = 'mailto:' + encodeURIComponent(m.applicant_email || '') +
    '?subject=' + encodeURIComponent(subject) +
    '&body=' + encodeURIComponent(d.draft || '');
  d.emailedAt = new Date().toLocaleTimeString();
  updateLog(appId, 'PENDED', 'document request emailed to the merchant');
  renderKeepScroll();
}
function startEdit(appId){ EDITING[appId] = true; render(); }
function cancelEdit(appId){ EDITING[appId] = false; render(); }
function saveEdit(appId){
  const ta = document.getElementById('draft-' + appId);
  if (!ta) return;
  const m = MERCHANTS.find(x => x.application_id === appId);
  DECISIONS[appId] = { action:'EDITED', note:'draft edited by underwriter, not yet approved',
    draft: ta.value, ts:new Date().toLocaleTimeString() };
  updateLog(appId, 'EDITED', 'draft edited, awaiting approval');
  EDITING[appId] = false;
  render();
}

function decisionGuide(r, m){
  const bl = r.blockers || [];
  const merchantClosable = bl.filter(b => b.who === 'MERCHANT');
  const bankOnly = bl.filter(b => b.who === 'BANK' || b.who === 'NOBODY');
  const retry = bl.filter(b => b.who === 'RETRY');
  let q, opts = [];
  if (r.headline === 'FAST-TRACK RECOMMENDED'){
    q = 'Do you agree that what was verified is enough to board this merchant now?';
    opts = ['<b>Approve</b> - board on the recommendation. Everything required was verified by a Success result.',
            '<b>Escalate</b> - if you know something the file does not show.'];
  } else if (r.headline === 'MANUAL UNDERWRITING REQUIRED'){
    q = 'This is an exposure routing decision, not a fraud question. Judge the exposure, not the applicant.';
    opts = ['Pull the credit bureau report and verify the stated Merchant Processing Exposure (EG-4).',
            'Obtain processing statements or financials - required here under EG-5.',
            'Check relationship history with Merchant Payment Services where applicable.'];
  } else {
    q = 'Identity and business evidence is ' + (bl.some(b=>b.state==='FAIL') ? 'CONTRADICTED' : 'INCOMPLETE') +
        '. Judge whether the gap is a fraud signal or a data problem.';
    if (merchantClosable.length)
      opts.push('<b>Approve the drafted request</b> - ' + merchantClosable.length +
        ' item(s) the merchant can close with a document. This is the least-burdensome path and keeps the application open.');
    if (retry.length)
      opts.push('<b>Re-run later</b> - ' + retry.length + ' item(s) failed on a vendor outage, not on applicant behaviour.');
    if (bankOnly.length)
      opts.push('<b>Escalate internally</b> - ' + bankOnly.length +
        ' item(s) only the bank can resolve. Do not ask the merchant about these.');
    opts.push('<b>Decide on what you have</b> - you may accept or decline on the verified evidence. The agent never declines; that call is yours (VP-12.1).');
  }
  let h = '<div class="decide"><h4>Your decision</h4><p class="dq">' + esc(q) + '</p><ul class="dopts">';
  for (const o of opts) h += '<li>' + o + '</li>';
  return h + '</ul></div>';
}

// ---------- the underwriter view: verdict first, evidence on demand ----------
function verdictClass(rec){
  if (rec === 'FAST-TRACK RECOMMENDED') return 'v-pass';
  if (rec === 'MANUAL UNDERWRITING REQUIRED') return 'v-manual';
  return 'v-refuse';
}
function verdictLabel(status, rec){
  if (rec === 'FAST-TRACK RECOMMENDED') return 'OK &mdash; FAST-TRACK RECOMMENDED';
  if (rec === 'MANUAL UNDERWRITING REQUIRED') return 'MANUAL UNDERWRITING REQUIRED';
  if (status === 'ESCALATE-FRAUD-REVIEW') return 'NEEDS REVIEW &mdash; POTENTIAL FRAUD';
  if (rec === 'INSUFFICIENT EVIDENCE') return 'NEEDS REVIEW &mdash; INSUFFICIENT EVIDENCE';
  return 'REFER TO UNDERWRITER';
}
function glanceStrip(g){
  const tile = (label, value, cls) =>
    '<div class="stat"><div class="statv ' + (cls||'') + '">' + value + '</div>' +
    '<div class="statl">' + label + '</div></div>';
  return '<div class="stats">' +
    tile('Eligibility (EG-1)', g.eligibility, g.eligibility === 'ELIGIBLE' ? 'ok' : 'no') +
    tile('Exposure (MPE)', '$' + g.mpe.toLocaleString(), '') +
    tile('Profile (VP-7)', g.profile.replace(' ', '<br>'), '') +
    tile('Hard gates', g.gatesPassed + ' / ' + g.gatesTotal,
         g.gatesPassed === g.gatesTotal ? 'ok' : 'no') +
    tile('Score (need ' + g.threshold + ')', g.score + ' / 100',
         g.score >= g.threshold ? 'ok' : 'no') +
    tile('Spend', '$' + g.spend.toFixed(2) + '<br><span class="muted">of $' + g.ceiling.toFixed(2) + '</span>', '') +
    '</div>';
}
function blockersBlock(bl){
  if (!bl.length) return '<p class="ok"><b>Nothing is blocking this application.</b> Every active hard gate passed.</p>';
  let h = '<h4>What is blocking this &mdash; ' + bl.length + ' item' + (bl.length>1?'s':'') + '</h4><ol class="blockers">';
  for (const b of bl)
    h += '<li><b>' + esc(b.plain) + '</b> <span class="' + (b.state==='FAIL'?'no':'warn2') + '">[' + b.state + ']</span>' +
         '<div class="muted">' + esc(b.meaning) + '</div>' +
         '<div class="eviline">Evidence: ' + esc(b.detail) + '</div>' +
         '<div class="muted">Gate: <code>' + esc(b.gate) + '</code></div></li>';
  return h + '</ol>';
}
function rulesBlock(rules){
  if (!rules.length) return '';
  let h = '<h4>Rules applied</h4><ul class="rules">';
  for (const r of rules) h += '<li><b>' + esc(r.id) + '</b> &mdash; ' + esc(r.text) + '</li>';
  return h + '</ul>';
}

function renderResult(id){
  const el = document.getElementById('result-' + id);
  if (!el) return;
  const r = RESULTS[id];
  if (!r){ el.innerHTML = ''; return; }
  if (r.status === 'RUNNING'){ el.innerHTML = '<p class="running">Agent is working&hellip; this takes a few seconds.</p>'; return; }
  if (r.status === 'ERROR'){ el.innerHTML = '<p class="no"><b>Could not run.</b> ' + esc(r.error) + '</p>'; return; }

  const m = MERCHANTS.find(x => x.application_id === id);
  const policy = simulateCase(m);      // independent check, always computed

  // ----- LIVE -----
  if (r.mode === 'live'){
    const p = parseAgentOutput(r.raw);
    let h = '';
    if (!p.ok){
      h += '<div class="verdict v-refuse"><b>Agent output did not match format</b>' +
           '<div class="vsub">The model answered but did not use the labels. Nothing crashed. ' +
           'Found ' + Object.keys(p.fields).length + ' of ' + FIELD_ORDER.length + ' fields. Raw reply below.</div></div>';
      h += '<pre class="raw">' + esc(r.raw) + '</pre>';
      el.innerHTML = h; return;
    }
    const agentRec = (p.fields.RECOMMENDATION || '').toUpperCase();
    const agrees = agentRec.indexOf(policy.headline.split(' ')[0]) !== -1;
    h += '<div class="verdict ' + verdictClass(policy.headline) + '">' +
         esc(p.fields.STATUS || 'STATUS not returned') +
         '<div class="vsub">' + esc(p.fields.RECOMMENDATION || '') + '</div></div>';
    h += agrees
      ? '<p class="ok"><b>Independent policy check agrees.</b> Running the same evidence through the policy engine also gives &ldquo;' + esc(policy.headline) + '&rdquo;.</p>'
      : '<p class="no"><b>DISAGREEMENT &mdash; do not accept without review.</b> The agent said &ldquo;' + esc(p.fields.RECOMMENDATION) +
        '&rdquo;; the policy engine on the same evidence says &ldquo;' + esc(policy.headline) + '&rdquo;. Treat this as a finding.</p>';
    h += '<h4>Why, in the agent&rsquo;s words</h4><p class="why">' + esc(p.fields.WHY || '(no WHY returned)') + '</p>';
    h += glanceStrip(policy.glance);
    h += verifiedBlock(policy.verified, policy.glance.gatesTotal);
    h += blockersBlock2(policy.blockers);
    h += decisionGuide(policy, m);
    const claimed = extractPolicyIds(r.raw);
    const fabricated = claimed.filter(id => !verifyPolicyId(id));
    h += citationTags(claimed, []);
    h += fabricated.length
      ? '<p class="no"><b>The agent cited ' + fabricated.length + ' policy section(s) that do not exist: ' +
        esc(fabricated.join(', ')) + '.</b> This is a fabricated citation. Record it as a failure in your evals.</p>'
      : '<p class="ok">All ' + claimed.length + ' policy sections the agent cited were found in the loaded policy files.</p>';

    h += '<details><summary><b>Audit trail</b> &mdash; all 15 agent fields, the policy engine&rsquo;s own working, and the raw reply</summary>' +
         (p.missing.length ? '<p class="no">' + p.missing.length + ' field(s) missing: ' + esc(p.missing.join(', ')) + '</p>' : '') +
         '<h4>The agent&rsquo;s labelled output</h4>' + fieldRows(p.fields, true) +
         rulesBlock(policy.rules) +
         '<h4>Policy engine: gate by gate</h4>' + gatesTable(policy.fields.HARD_GATES) +
         '<h4>Policy engine: score line by line</h4>' + scoreTable(policy.fields.CONFIDENCE_SCORE) +
         '<h4>Every check that ran, in order</h4>' + traceTable(policy.fields.CASCADE_TRACE) +
         '<h4>Raw reply, exactly as written</h4><pre class="raw">' + esc(r.raw) + '</pre>' +
         '<p class="muted">Tokens: ' + esc(r.usage) + ' &middot; model ' + esc(MODEL) + '</p>' +
         '</details>';
    h += gateBlock(id);
    el.innerHTML = h; return;
  }

  // ----- SIMULATED -----
  const f = r.fields;
  let h = '<div class="verdict ' + verdictClass(r.headline) + '">' + verdictLabel(r.status, r.headline) +
          '<div class="vsub">' + esc(m.business_legal_name) + ' &middot; ' + esc(m.application_id) + '</div></div>';
  h += '<p class="simtag">Simulated &mdash; policy engine only, no model call, $0.00 &middot; ' + esc(r.ts) + '</p>';
  h += glanceStrip(r.glance);
  h += verifiedBlock(r.verified, r.glance.gatesTotal);
  h += blockersBlock2(r.blockers);
  h += decisionGuide(r, m);
  h += '<h4>Why</h4><p class="why">' + esc(f.WHY) + '</p>';
  if (f.RELATIONSHIP_PROVENANCE && f.RELATIONSHIP_PROVENANCE.indexOf('none') !== 0)
    h += '<h4>Existing bank relationship</h4><p class="why">' + esc(f.RELATIONSHIP_PROVENANCE) + '</p>';
  h += rulesBlock(r.rules);
  h += citationTags(r.citedPolicy, r.citedRecords);
  h += '<details><summary><b>Audit trail</b> &mdash; gates, score, every check, and all 15 fields</summary>' +
       '<h4>Gate by gate</h4>' + gatesTable(f.HARD_GATES) +
       '<h4>Score line by line</h4>' + scoreTable(f.CONFIDENCE_SCORE) +
       '<h4>Every check that ran, in order</h4>' + traceTable(f.CASCADE_TRACE) +
       '<h4>Cost and budget</h4><p>' + esc(f.COST) + '</p>' +
       '<h4>Proposed merchant step-up</h4><p>' + esc(f.STEP_UP) + '</p>' +
       '<h4>Citations</h4><p>' + esc(f.CITATIONS) + '</p>' +
       '<h4>Stopping rule</h4><p>' + esc(f.STOP_RULE) + '</p>' +
       '<h4>All 15 labelled fields</h4>' + fieldRows(f, false) +
       '</details>';
  h += gateBlock(id);
  el.innerHTML = h;
}

function modeHTML(){
  const m = getMode();
  return '<div id="settings"><h2 style="margin-top:0">Run mode</h2>' +
    '<p><label><input type="radio" name="mode" ' + (m==='sim'?'checked':'') +
      ' onchange="setMode(\'sim\')"> <b>Simulation</b> &mdash; runs the policy engine in this page. ' +
      'Costs nothing, needs no API key, gives the same 15 labelled fields. Good for demos and for checking the policy.</label></p>' +
    '<p><label><input type="radio" name="mode" ' + (m==='live'?'checked':'') +
      ' onchange="setMode(\'live\')"> <b>Live agent</b> &mdash; sends the case to ' + MODEL +
      '. Needs your API key. About $' + estimateCost(MERCHANTS[0]).usd.toFixed(2) + ' per case at ' + MODEL + ' pricing; the system prompt is cached, so repeat runs cost much less.</label></p>' +
    '<p class="muted">Simulation proves the <i>policy</i>. Only the live agent proves the <i>agent</i> &mdash; ' +
    'your capstone evals in Section C need at least one real run.</p></div>';
}

// ---------- THE CONSOLE (prompt 10) — token classes only ----------
let SELECTED = null;
function selectCase(id){ SELECTED = id; render(); }

function badge(text, kind){ return '<span class="badge ' + kind + '">' + text + '</span>'; }
// "REFUSED" was wrong: what is refused is fast-track handling, not the application.
// The application is referred, and a referral is not an adverse action (VP-15, EG-3).
// Red is now reserved for contradicted evidence, so the badge alone tells an
// underwriter whether this is a fraud question or a paperwork one.
function verdictBadge(rec, kind){
  if (rec === 'FAST-TRACK RECOMMENDED')      return badge('OK &middot; FAST-TRACK', 'ok');
  if (rec === 'MANUAL UNDERWRITING REQUIRED')return badge('MANUAL UNDERWRITING', 'warn');
  if (kind === 'FRAUD REVIEW')               return badge('NEEDS REVIEW &middot; POTENTIAL FRAUD', 'danger');
  if (rec === 'INSUFFICIENT EVIDENCE')       return badge('NEEDS REVIEW &middot; INSUFFICIENT EVIDENCE', 'danger');
  return badge('REFER TO UNDERWRITER', 'warn');
}
function decisionBadge(a){
  return a === 'APPROVED' ? badge('APPROVED','ok')
       : a === 'DENIED'   ? badge('DENIED','danger')
       : a === 'PENDED'   ? badge('PENDED','warn')
       : a === 'EDITED'   ? badge('EDITED','warn') : badge('AWAITING','neutral');
}

/* ---- presentation, redefined over the Section A versions ---- */
function gatesTable(g){
  let h = '<div class="scrollx"><table class="tbl"><tr><th>Gate</th><th>Plain question</th><th>Status</th></tr>';
  for (const [k,v] of Object.entries(g))
    h += '<tr><td class="mono t-muted">' + esc(k) + '</td><td>' + esc(GATE_PLAIN[k]||'') + '</td><td>' +
      (v==='PASS'?badge('PASS','ok'):v==='FAIL'?badge('FAIL','danger'):badge('INCOMPLETE','warn')) + '</td></tr>';
  return h + '</table></div>';
}
function scoreTable(cs){
  let h = '<div class="scrollx"><table class="tbl"><tr><th>Category</th><th>Max</th><th>Awarded</th><th>Withheld</th><th>Why</th></tr>';
  for (const l of cs.lines)
    h += '<tr><td>' + esc(l.label) + '</td><td>' + l.max + '</td><td><b>' + l.awarded +
         '</b></td><td class="t-muted">' + l.withheld + '</td><td class="t-2">' + esc(l.why) + '</td></tr>';
  return h + '</table></div><p><b>Total ' + cs.total + ' / 100</b> under ' + esc(cs.profile) +
    ' &mdash; threshold ' + cs.threshold + '.</p>';
}
function traceTable(tr){
  let h = '<div class="scrollx"><table class="tbl"><tr><th>#</th><th>Tool</th><th>Question</th><th>Result</th><th>Cost</th></tr>';
  tr.forEach((t,i) => {
    h += '<tr><td class="t-muted">' + (i+1) + '</td><td class="mono">' + esc(t.tool) + '</td><td class="t-2">' +
      esc(t.question) + '</td><td>' + (t.status==='Success'?badge('Success','ok'):badge(esc(t.status),'warn')) +
      (t.reasons ? '<div class="t-muted">' + esc(t.reasons) + '</div>' : '') + '</td><td class="mono">' +
      (t.cost === 0 || t.cost == null ? 'free' : '$' + Number(t.cost).toFixed(2)) + '</td></tr>';
  });
  return h + '</table></div>';
}
function fieldRows(f, missing){
  let h = '';
  for (const key of FIELD_ORDER){
    const v = f[key];
    let cell;
    if (v === undefined || v === null || v === ''){
      if (!missing) continue;
      cell = '<span class="t-danger">not returned by the agent</span>';
    } else if (key === 'HARD_GATES' && typeof v === 'object') cell = gatesTable(v);
    else if (key === 'CONFIDENCE_SCORE' && typeof v === 'object') cell = scoreTable(v);
    else if (key === 'CASCADE_TRACE' && Array.isArray(v)) cell = traceTable(v);
    else cell = esc(v).replace(/\n/g,'<br>');
    h += '<div class="field"><div class="k">' + key + '</div><div class="v' +
         (key==='WHY'?' why':'') + '">' + cell + '</div></div>';
  }
  return h;
}
function glanceStrip(g){
  const t = (n, l, cls) => '<div class="stat ' + (cls||'') + '"><div class="n">' + n +
    '</div><div class="l">' + l + '</div></div>';
  return '<div class="scoreboard">' +
    t(g.eligibility === 'ELIGIBLE' ? 'ELIGIBLE' : 'MANUAL', 'Eligibility', g.eligibility==='ELIGIBLE'?'ok':'warn') +
    t('$' + g.mpe.toLocaleString(), 'Exposure') +
    t(g.gatesPassed + '/' + g.gatesTotal, 'Hard gates', g.gatesPassed===g.gatesTotal?'ok':'danger') +
    t(g.score, 'Score / 100', g.score >= g.threshold ? 'ok' : 'danger') +
    t('$' + g.spend.toFixed(2), 'Spend') + '</div>';
}
function deriveVerified(gates, tools){
  const out = [];
  for (const [g, st] of Object.entries(gates)){
    if (st !== 'PASS') continue;
    const ev = tools.filter(t => t.hard_gate === g && t.result_status === 'Success');
    out.push({ gate:g, plain: GATE_PLAIN[g] || g.replace(/_/g,' '),
      detail: ev.length ? ev.map(t => t.tool_name).join(', ') : 'derived from the checks above' });
  }
  return out;
}
function verifiedBlock(v, total){
  if (!v.length) return '';
  let h = '<details class="sub" open><summary><b>What was verified &mdash; ' + v.length + ' of ' + total +
    '</b> <span class="t-muted">you do not need to re-check these</span></summary><ul class="vgrid">';
  for (const x of v) h += '<li><span class="dot ok"></span> ' + esc(x.plain) +
    ' <span class="t-muted mono">' + esc(x.detail) + '</span></li>';
  return h + '</ul></details>';
}
function blockersBlock2(bl){
  if (!bl.length) return '<p class="t-ok"><b>Nothing is unresolved.</b> Every active hard gate was satisfied by a Success result.</p>';
  let h = '<div class="h4">What could not be established &mdash; ' + bl.length + '</div><ol class="blockers">';
  for (const b of bl)
    h += '<li><b>' + esc(b.plain) + '</b> ' +
      (b.state==='FAIL'?badge('CONTRADICTED','danger'):badge('NOT ESTABLISHED','warn')) +
      '<div class="t-2">What we saw: ' + esc(b.detail) + '</div>' +
      '<div class="closeline"><b>' + esc(b.whoLabel) + '.</b> ' + esc(b.how) + '</div></li>';
  return h + '</ol>';
}
function rulesBlock(rules){
  if (!rules.length) return '';
  let h = '<div class="h4">Rules applied</div><ul>';
  for (const r of rules) h += '<li><b class="mono">' + esc(r.id) + '</b> &mdash; <span class="t-2">' + esc(r.text) + '</span></li>';
  return h + '</ul>';
}
function citationTags(policyIds, recordIds){
  let bad = 0, h = '<div class="h4">Sources</div><div>';
  for (const id of policyIds){
    const hit = verifyPolicyId(id); if (!hit) bad++;
    h += '<span class="chip cite ' + (hit?'t-ok':'t-danger') + '" title="' +
      esc(hit ? hit.file + ' - ' + hit.text : 'NOT FOUND in any loaded policy file') + '">' +
      esc(id) + (hit?'':' NOT FOUND') + '</span> ';
  }
  for (const id of recordIds){
    const hit = verifyRecordId(id); if (!hit) bad++;
    h += '<span class="chip cite ' + (hit?'':'t-danger') + '" title="' +
      esc(hit || 'NOT FOUND in the loaded data') + '">' + esc(id) + (hit?'':' NOT FOUND') + '</span> ';
  }
  h += '</div>';
  if (bad) h = '<div class="error-note"><b>' + bad + ' citation(s) could not be verified.</b> ' +
    'A source that does not exist is a fabrication &mdash; treat this result as unusable.</div>' + h;
  return h;
}
function gateBlock(appId){
  const m = MERCHANTS.find(x => x.application_id === appId);
  const r = RESULTS[appId], d = DECISIONS[appId];
  const draft = (d && d.draft) || draftFor(m, r);
  const merchantFacing = draft.indexOf('Underwriter note') !== 0;
  const canPend = (r.blockers || []).filter(b => b.who === 'MERCHANT').length;

  let h = '<div class="sub">';
  h += d ? '<p>' + decisionBadge(d.action) + ' <span class="t-muted">at ' + esc(d.ts) + '</span>' +
           (d.note ? '<div class="t-2">' + esc(d.note) + '</div>' : '') + '</p>'
         : '<p>' + badge('AWAITING DECISION','neutral') + ' <span class="t-muted">this case is not complete</span></p>';

  if (d && d.action === 'DENIED')
    h += '<div class="error-note"><b>Adverse action recorded.</b> Where a consumer report was used in this ' +
         'decision, the applicant must receive the prescribed notice (VP-15.1, VP-15.5). The agent did not ' +
         'make this decision &mdash; you did.</div>';
  if (d && d.action === 'PENDED')
    h += '<p class="t-2">The request below goes to the merchant portal on approval. The application stays open.</p>';
  if (d && d.override)
    h += '<div class="error-note"><b>Approved against the recommendation.</b> The reason is in the audit trail.</div>';

  if (EDITING[appId]){
    h += '<p class="t-muted">' + (merchantFacing
      ? 'This is what the merchant would see. It must not contain scores, coefficients or vendor reason codes (VP-12.10).'
      : 'This note is for the case file, not the merchant.') + '</p>';
    h += '<textarea id="draft-' + appId + '" rows="12">' + esc(draft) + '</textarea>';
    h += '<p><button class="btn primary" onclick="saveEdit(\'' + appId + '\')">Save draft</button> ' +
         '<button class="btn" onclick="cancelEdit(\'' + appId + '\')">Cancel</button></p>';
  } else {
    h += '<details><summary>' + (merchantFacing ? 'Show the request the merchant would receive' : 'Show the note for the file') +
         '</summary><div class="well">' + esc(draft) + '</div>' +
         '<p><button class="btn" onclick="startEdit(\'' + appId + '\')">Edit this draft</button></p></details>';
    h += '<p><button class="btn approve" onclick="decide(\'' + appId + '\',\'APPROVE\')">Approve</button> ' +
         '<button class="btn" onclick="decide(\'' + appId + '\',\'PEND\')">Pend' +
         (canPend ? ' &mdash; request ' + canPend + ' document(s)' : '') + '</button> ' +
         '<button class="btn danger" onclick="decide(\'' + appId + '\',\'DENY\')">Deny</button></p>';
  }
  h += '</div>';
  return h;
}
function decisionGuide(r, m){
  const bl = r.blockers || [];
  const mc = bl.filter(b => b.who === 'MERCHANT'), bank = bl.filter(b => b.who === 'BANK' || b.who === 'NOBODY'),
        rt = bl.filter(b => b.who === 'RETRY');
  let q, opts = [];
  if (r.headline === 'FAST-TRACK RECOMMENDED'){
    q = 'Do you agree that what was verified is enough to board this merchant now?';
    opts = ['<b>Approve</b> &mdash; board on the recommendation. Everything required was verified by a Success result.',
            '<b>Pend</b> &mdash; only if you want something the file does not already contain.',
            '<b>Deny</b> &mdash; if you know something the file does not show.'];
  } else if (r.headline === 'MANUAL UNDERWRITING REQUIRED'){
    q = 'This is an exposure routing decision, not a fraud question. Judge the exposure, not the applicant.';
    opts = ['Pull the credit bureau report and verify the stated Merchant Processing Exposure (EG-4).',
            'Obtain processing statements or financials &mdash; required here under EG-5.',
            'Check relationship history with Merchant Payment Services where applicable.'];
  } else {
    q = 'Identity and business evidence is ' + (bl.some(b=>b.state==='FAIL')?'CONTRADICTED':'INCOMPLETE') +
        '. Judge whether the gap is a fraud signal or a data problem.';
    if (mc.length) opts.push('<b>Pend</b> &mdash; request the ' + mc.length +
      ' item(s) the merchant can close with a document. Least-burdensome path; the application stays open.');
    if (rt.length) opts.push('<b>Re-run later</b> &mdash; ' + rt.length + ' item(s) failed on a vendor outage, not applicant behaviour.');
    if (bank.length) opts.push('<b>Route internally</b> &mdash; ' + bank.length +
      ' item(s) only the bank can resolve. Do not ask the merchant about these.');
    opts.push('<b>Approve or Deny on what you have</b> &mdash; you may decide on the verified evidence alone. The agent never denies; that call is yours (VP-12.1, VP-13.4).');
  }
  let h = '<div class="sub"><div class="h4">Your decision</div><p><b>' + esc(q) + '</b></p><ul>';
  for (const o of opts) h += '<li class="t-2">' + o + '</li>';
  return h + '</ul></div>';
}


// The single sentence that states the decision. Everything else is support.
function theAsk(r, m){
  const bl = r.blockers || [];
  if (r.headline === 'FAST-TRACK RECOMMENDED')
    return 'Every required check passed. Approve to board, or hold it if you know something the file does not.';
  if (r.headline === 'MANUAL UNDERWRITING REQUIRED')
    return 'Not eligible for systematic decisioning on exposure. This is a routing call, not a fraud call.';
  const mc = bl.filter(b => b.who === 'MERCHANT');
  const first = mc[0] || bl.find(b => b.state === 'FAIL') || bl[0];
  if (!first) return 'Review and decide.';
  let lead = (first.human || '').split(/(?<=\.)\s+/)[0] ||
             (first.plain.replace(/\?$/, '') + ' could not be established.');
  if (mc.length) lead += ' The merchant can close pending criteria with document upload.';
  else lead += ' Nothing here can be closed by the merchant.';
  return lead;
}
function primaryAction(r){
  if (r.headline === 'FAST-TRACK RECOMMENDED') return 'APPROVE';
  if ((r.blockers || []).some(b => b.who === 'MERCHANT')) return 'PEND';
  return null;
}

/* ---- FRAUD SIGNALS - reported on every case, ranked worst first (E-06, E-08, E-09) ----
   A signal is something to judge, never a conclusion. The agent does not decide fraud
   (VP-12.1). Rule IDs appear only where the rule genuinely governs the finding; an
   invented citation would be flagged by citationTags and would be worse than none. */
const FRAUD_CODES = {
  'synthetic_identity_pattern_detected':
    { rank:1, rule:'', plain:'The identity matches a known synthetic-identity pattern.' },
  'dob_ssn_issuance_mismatch':
    { rank:1, rule:'', plain:'The tax identifier appears to have been issued before the stated date of birth.' },
  'identity_element_conflict_RP-5':
    { rank:1, rule:'RP-5', plain:'The deposit record on file contradicts the application on a core identity element. Conflict inverts the signal - the relationship counts against the file, not for it.' },
  'opened_under_superseded_idv_standard_RP-4':
    { rank:1, rule:'RP-4', plain:'The seasoned deposit account was opened under an identity standard since retired, so its age provides no credit at all.' },
  'identity_velocity_across_applications_RP-8':
    { rank:2, rule:'RP-8', plain:'The same identity element appears across other recent applications.' },
  'domain_age_contradicts_claimed_formation':
    { rank:2, rule:'VP-16.2', plain:'The website domain was registered long after the claimed formation date, contradicting the claim.' },
  'registry_lists_different_officer':
    { rank:2, rule:'', plain:'The state registry names a different officer than the applicant.' },
  'applicant_not_named_in_registry_role':
    { rank:2, rule:'', plain:'The applicant is not named in the controlling role on the registry filing.' },
  'account_holder_is_registry_officer_not_applicant':
    { rank:2, rule:'', plain:'The settlement account is held by the registry officer, not by the applicant.' },
  'account_holder_name_mismatch':
    { rank:2, rule:'', plain:'The settlement account is not held in the applicant or business name.' },
  'no_filing_found_exact_legal_name':
    { rank:3, rule:'VP-5.1', plain:'No registration filing exists under the exact legal name.' },
  'no_filing_found_under_approved_variations':
    { rank:3, rule:'VP-5.1', plain:'No filing exists under any approved variation, the DBA, or neighbouring jurisdictions.' },
  'seasoning_without_substance_RP-6':
    { rank:3, rule:'RP-6', plain:'The account is seasoned but shows no payroll, no tax payments and almost no counterparties. Age without activity is not evidence.' },
  'address_is_residential_not_commercial_registered':
    { rank:3, rule:'', plain:'The business address is a residential unit, not a commercial filing address.' },
  'business_address_conflicts_with_address_on_file':
    { rank:3, rule:'', plain:'The business address conflicts with the address already on file.' },
  'account_holder_name_partial_mismatch':
    { rank:4, rule:'', plain:'The settlement account name only partially matches the applicant.' },
  'review_burst_pattern_recent_listing':
    { rank:2, rule:'VP-16.5', plain:'The public listing was created days ago with a burst of five-star reviews from accounts with no history, contradicting the claimed operating history.' },
  'no_web_presence_found_anywhere':
    { rank:3, rule:'VP-16.5', plain:'No public listing, customer reviews or social profile exists under the business name or its DBA.' },
  'reviews_name_registry_officer_not_applicant':
    { rank:3, rule:'', plain:'Public customer reviews consistently name the registry officer as the owner, not the applicant.' }
};
const FRAUD_TOOLS = ['identity_verification','synthetic_identity_screen','phone_possession_link',
  'device_session_risk','email_risk','sanctions_screening','negative_merchant_history',
  'bank_account_ownership','cross_application_identity_linkage','rdap_domain_age',
  'internal_deposit_relationship_provenance','deposit_behavioral_profile',
  'business_registration_lookup','business_registration_variation_search','business_address_verification',
  'merchant_web_presence_reviews'];

function fraudSignals(m){
  const tools = TOOL_EVIDENCE[m.application_id] || [];
  const seen = {}, out = [];
  for (const t of tools)
    for (const c of (t.reason_codes || [])){
      const d = FRAUD_CODES[c];
      if (!d || seen[c]) continue;
      seen[c] = 1;
      out.push({ rank:d.rank, plain:d.plain, rule:d.rule, code:c, tool:t.tool_name });
    }
  // The pattern outranks its parts: nothing filed anywhere, at a residential address,
  // is the shell-company shape - and no single miss says that on its own (E-06).
  if (seen['no_filing_found_exact_legal_name'] && seen['no_filing_found_under_approved_variations'])
    out.push({ rank:0, code:'shell_company_pattern', rule:'VP-5.1',
      tool:'business_registration_variation_search',
      plain:'Shell-company shape: no filing under the exact legal name, none under any approved variation, DBA or neighbouring jurisdiction' +
        (seen['address_is_residential_not_commercial_registered'] ? ', and the address is a residential unit' : '') +
        '. Judge it as a pattern, not as proof - VP-5.1 holds that a no-match is unresolved evidence and is not proof of fraud.' });
  out.sort((a,b) => a.rank - b.rank);
  return out;
}
// A check that returned `No match` or `Contradictory` COMPLETED - it produced a
// finding, and that finding is already reported as a signal. Only these statuses
// mean the control never ran, which is the only case that is not a clearance.
const OUTAGE_STATUS = ['Unavailable','Error','Not called','Timeout','PENDING_LIVE'];
function fraudChecks(m){
  const tools = TOOL_EVIDENCE[m.application_id] || [];
  const gates = evaluateGates(m, tools);
  const rel = tools.filter(t => FRAUD_TOOLS.indexOf(t.tool_name) !== -1);
  return { done: rel.filter(t => t.result_status === 'Success'),
           // An outage on a gate another tool went on to satisfy is not a hole.
           open: rel.filter(t => OUTAGE_STATUS.indexOf(t.result_status) !== -1 &&
                                 (!t.hard_gate || gates[t.hard_gate] !== 'PASS')) };
}
function fraudPanel(m){
  const sig = fraudSignals(m), chk = fraudChecks(m);
  let h = '<div class="h4">Fraud checks</div>';
  if (sig.length){
    h += '<p class="t-2">' + sig.length + ' signal' + (sig.length > 1 ? 's' : '') +
      ', most serious first. Signals to judge, not findings &mdash; the agent never concludes fraud (VP-12.1).</p><ol class="openlist">';
    for (const x of sig)
      h += '<li><b>' + esc(x.plain) + '</b>' +
        (x.rule ? ' <span class="chip cite mono">' + esc(x.rule) + '</span>' : '') +
        '<div class="t-muted mono">' + esc(x.tool) + ' &middot; ' + esc(x.code) + '</div></li>';
    h += '</ol>';
  } else {
    h += '<p class="t-ok"><b>No fraud signal was raised.</b> ' + chk.done.length +
      ' fraud-relevant checks completed and returned clean.</p>';
  }
  if (chk.open.length)
    h += '<p class="t-2"><b>Not a clearance.</b> ' + chk.open.length + ' fraud-relevant control' +
      (chk.open.length > 1 ? 's' : '') + ' never ran: <span class="mono">' +
      esc(chk.open.map(t => t.tool_name + ' (' + t.result_status + ')').join(', ')) +
      '</span>. An unreachable source is an outage, not a pass (VP-5.2). Treat these as open, ' +
      'not as clean.</p>';
  return h;
}

/* ---- WHAT PASSED, WHAT DID NOT (E-07) ---- */
function passFail(r){
  const g = r.glance, bl = r.blockers || [];
  const bad = bl.filter(b => b.state === 'FAIL'), gap = bl.filter(b => b.state !== 'FAIL');
  const name = b => b.plain.replace(/\?$/, '');
  let h = '<p class="t-2"><b>' + g.gatesPassed + ' of ' + g.gatesTotal + ' hard gates passed.</b>';
  if (bad.length) h += ' <span class="t-danger">' + bad.length + ' contradicted:</span> ' + esc(bad.map(name).join(', ')) + '.';
  if (gap.length) h += ' ' + gap.length + ' not established: ' + esc(gap.map(name).join(', ')) + '.';
  if (!bl.length) h += ' Nothing is contradicted and nothing is outstanding.';
  return h + '</p>';
}

/* ---- BUDGET DECISIONS - why money was or was not spent (E-07) ---- */
function costPanel(m){
  const tools = TOOL_EVIDENCE[m.application_id] || [];
  const exc = tools.find(t => t.vp_9_5_exception), dec = tools.find(t => t.result_status === 'Not called');
  if (!exc && !dec) return '';
  let h = '<div class="h4">Budget decisions</div>';
  if (exc){
    const c = exc.vp_9_5_exception.conditions_evidenced || {};
    h += '<div class="sub"><p><b>Exception invoked (VP-9.5)</b> &mdash; $' +
      Number(exc.vp_9_5_exception.quoted_cost || 0).toFixed(2) + ' spent above the $5.00 ceiling on <span class="mono">' +
      esc(exc.tool_name) + '</span>, which returned ' + esc(exc.result_status) + '.</p>' +
      '<p class="t-2">Permitted only because all five conditions held. Affordability is never the justification &mdash; only decisiveness is:</p><ul>' +
      '<li><b>(a) the gate was incomplete, not failed</b> &mdash; ' + esc(c.a_gate_incomplete_not_failed || 'not recorded') + '</li>' +
      '<li><b>(b) lowest-cost sufficient option</b> &mdash; ' + esc(c.b_lowest_cost_sufficient || 'not recorded') + '</li>' +
      '<li><b>(c) decisive</b> &mdash; ' + esc(c.c_decisive || 'not recorded') + '</li>' +
      '<li><b>(d) not previously attempted</b> &mdash; ' + esc(c.d_not_previously_attempted || 'not recorded') + '</li>' +
      '<li><b>(e) eligible for systematic decisioning</b> &mdash; ' + esc(c.e_eg_eligible || 'not recorded') + '</li>' +
      '</ul></div>';
  }
  if (dec)
    h += '<p class="t-2"><b>A paid check was declined (VP-9.6)</b> &mdash; <span class="mono">' + esc(dec.tool_name) +
      '</span> at $' + Number(dec.quoted_cost || 0).toFixed(2) +
      '. The case refers whatever it returns, so the spend could not change the outcome. Affordability is not justification.</p>';
  return h;
}

/* ---- WHAT TO DO NEXT - named documents, named owners (E-02, E-05, E-06, E-09) ---- */
function nextActions(r, m){
  const bl = r.blockers || [], sig = fraudSignals(m), acts = [];
  const name = b => b.plain.replace(/\?$/, '');
  if (sig.length && bl.some(b => b.state === 'FAIL'))
    acts.push(['Escalate to fraud review first',
      'Evidence contradicts a claim on this file. Resolve the contradiction before requesting anything from the merchant: a document cannot cure a contradicted identity, and asking for one signals what we have seen.']);
  for (const b of bl.filter(x => x.who === 'MERCHANT'))
    acts.push(['Request from the merchant', b.how + ' Closes: ' + name(b) + '.']);
  for (const b of bl.filter(x => x.who === 'RETRY'))
    acts.push(['Re-run when the vendor is back',
      name(b) + ' failed on an outage, not on applicant behaviour. No document substitutes for it and the merchant cannot help; re-run the check (VP-5.2).']);
  for (const b of bl.filter(x => x.who === 'BANK'))
    acts.push(['Route inside the bank', b.how]);
  for (const b of bl.filter(x => x.who === 'NOBODY'))
    acts.push(['Send to the fraud team', b.how]);
  const revFlag = (TOOL_EVIDENCE[m.application_id] || []).find(t =>
    t.tool_name === 'merchant_web_presence_reviews' && (t.reason_codes || []).some(c => FRAUD_CODES[c]));
  if (revFlag)
    acts.push(['Audit the public reviews yourself',
      'The reviews check raised a signal. Open the listing and judge the reviewer histories and listing age directly - the pattern matters more than the star rating.',
      '<a href="https://maps.example.com/place/' + encodeURIComponent(m.business_legal_name) +
      '" target="_blank" rel="noopener">Open the listing (simulated link)</a>']);
  if (sig.some(x => x.code === 'shell_company_pattern'))
    acts.push(['Treat as a possible shell company',
      'Ask for SU-3.1 registration or formation evidence and documentary verification together, before any other step. If the merchant cannot produce a filing receipt for an entity they claim to control, that answer is itself the finding.']);
  if (r.headline === 'MANUAL UNDERWRITING REQUIRED')
    acts.push(['Carry the completed fraud checks into manual underwriting',
      'The fraud controls above already ran and are listed with their results. EG-6 required them whichever path the case takes, so do not re-run them. Judge the exposure, which is the only open question.']);
  if (r.headline === 'FAST-TRACK RECOMMENDED' && (r.glance.profile || '').indexOf('P-2') === 0)
    acts.push(['Board with elevated monitoring, not extra paperwork',
      'This is a newly formed business on the P-2 thin-file profile. Thin file is not adverse (VP-6.1) and evidence a new business could not reasonably hold must not be demanded (VP-6.3). The proportionate control is monitoring: flag to loss prevention for elevated transaction monitoring over the opening months.']);
  return acts;
}
function nextBest(r, m){
  const acts = nextActions(r, m);
  if (!acts.length) return '';
  let h = '<div class="h4">What to do next</div><ol class="openlist">';
  for (const a of acts) h += '<li><b>' + esc(a[0]) + '</b><div class="t-2">' + esc(a[1]) +
    (a[2] ? ' ' + a[2] : '') + '</div></li>';
  return h + '</ol>';
}

/* ---- the documents behind "Pend" - upfront, so the underwriter knows what
   they are requesting before they click (underwriter feedback #1) ---- */
function docRequestTable(r){
  const mc = (r.blockers || []).filter(b => b.who === 'MERCHANT');
  if (!mc.length) return '';
  let h = '<details><summary><b>Documents to request &mdash; ' + mc.length + '</b></summary>' +
    '<div class="scrollx"><table class="tbl"><tr><th>Requested document</th><th>Closes</th></tr>';
  for (const b of mc)
    h += '<tr><td class="t-2">' + esc(SU_DOC[b.gate] || b.how) + '</td><td class="t-2">' +
      esc(b.plain.replace(/\?$/, '')) + '</td></tr>';
  return h + '</table></div></details>';
}

/* ---- the verdict summary: every top blocker, plus key observations,
   not just the single worst line (underwriter feedback) ---- */
function askSummary(r, m){
  const bl = r.blockers || [];
  if (r.headline === 'FAST-TRACK RECOMMENDED' || r.headline === 'MANUAL UNDERWRITING REQUIRED' || !bl.length)
    return '<p class="dask">' + esc(theAsk(r, m)) + '</p>';
  const order = { FAIL: 0, INCOMPLETE: 1 };
  const top = bl.slice().sort((a, b) => (order[a.state] || 1) - (order[b.state] || 1));
  const mc = bl.filter(b => b.who === 'MERCHANT');
  const closeLine = mc.length
    ? 'The merchant can close pending criteria with document upload.'
    : 'Nothing here can be closed by the merchant.';
  // Different gates can produce the same sentence (dependency chains especially).
  // Repeating it tells the underwriter nothing twice.
  const seen = {}, lines = [];
  const add = txt => { const t = (txt || '').split(/(?<=\.)\s/)[0];
    if (!t || seen[t]) return; seen[t] = 1; lines.push(t); };
  for (const b of top) add(b.human);
  const shown = lines.length;
  const tools = TOOL_EVIDENCE[m.application_id] || [];
  for (const t of tools){
    if (t.hard_gate) continue;
    for (const c of (t.reason_codes || [])) if (FRAUD_CODES[c]) add(FRAUD_CODES[c].plain);
  }
  let h = '<p class="dask">Summary of findings below. ' + esc(closeLine) + '</p><ul class="asklist">';
  for (const l of lines.slice(0, 5)) h += '<li class="t-2">' + esc(l) + '</li>';
  if (lines.length > 5)
    h += '<li class="t-muted">and ' + (lines.length - 5) + ' more in the table below.</li>';
  return h + '</ul>';
}

// The decision card: verdict, the ask, the buttons. Nothing else.
function decisionCard(id){
  const m = MERCHANTS.find(x => x.application_id === id);
  const r = RESULTS[id], d = DECISIONS[id];
  const pendCount = (r.blockers || []).filter(b => b.who === 'MERCHANT').length;
  const primary = primaryAction(r);
  const btn = (act, label, cls) =>
    '<button class="btn ' + (act === primary ? (cls || 'primary') : (cls === 'danger' ? 'danger' : '')) +
    '" onclick="decide(\'' + id + '\',\'' + act + '\')">' + label + '</button>';

  let h = '<div class="dcard">';
  h += '<div class="dverdict">' + verdictBadge(r.headline, r.kind) + '</div>';
  h += askSummary(r, m);
  if (d){
    h += '<p>' + decisionBadge(d.action) + ' <span class="t-muted">Kunal Vasavada &middot; ' + esc(d.ts) + '</span></p>';
    if (d.action === 'DENIED')
      h += '<textarea rows="2" placeholder="Reason / note for the file" oninput="setDecisionNote(\'' + id +
           '\', this.value)">' + esc(d.note || '') + '</textarea>';
    else if (d.note) h += '<div class="t-2">' + esc(d.note) + '</div>';
    if (d.action === 'PENDED')
      h += '<details open><summary><b>Request to the merchant</b> <span class="t-muted">prefilled &mdash; edit as needed</span></summary>' +
           '<textarea rows="14" oninput="setDecisionDraft(\'' + id + '\', this.value)">' + esc(d.draft || '') + '</textarea>' +
           (d.emailedAt
             ? '<p class="t-ok"><b>Email sent</b> to <span class="mono">' + esc(m.applicant_email) +
               '</span> &middot; ' + esc(d.emailedAt) + '</p>' +
               '<p class="t-muted">Opened in your mail client with the request prefilled. The address is ' +
               'synthetic, so nothing leaves this prototype.</p>' +
               '<p><button class="btn" onclick="sendViaOutlook(\'' + id + '\')">Open again</button></p>'
             : '<p><button class="btn primary" onclick="sendViaOutlook(\'' + id + '\')">Send via Outlook</button> ' +
               '<span class="t-muted">opens the draft in your mail client</span></p>') +
           '</details>';
    h += '<p><button class="btn" onclick="reopen(\'' + id + '\')">Change decision</button></p>';
  } else {
    h += '<div class="dactions">' +
      btn('APPROVE', 'Approve', 'approve') +
      btn('PEND', pendCount ? 'Pend &mdash; request ' + pendCount + ' document' + (pendCount>1?'s':'') : 'Pend') +
      btn('DENY', 'Deny', 'danger') + '</div>';
    h += docRequestTable(r);
  }
  return h + '</div>';
}
function reopen(id){ delete DECISIONS[id]; updateLog(id, 'AWAITING DECISION', 'decision reopened'); render(); }

// What is open, in the fewest words that still let you act.
function openItems(r){
  const bl = r.blockers || [];
  if (!bl.length) return '';
  let h = '<div class="h4">Open &mdash; ' + bl.length + '</div><ul class="openlist">';
  for (const b of bl)
    h += '<li><b>' + esc(b.plain.replace(/\?$/, '')) + '</b>' +
      (b.state === 'FAIL' ? ' ' + badge('CONTRADICTED','danger') : '') +
      '<div>' + esc(b.human) + '</div>' +
      '<div class="t-muted">' + esc(b.whoLabel) + ': ' + esc(b.how) + '</div></li>';
  return h + '</ul>';
}
function verifiedLine(r){
  const v = r.verified || [];
  if (!v.length) return '';
  return '<details><summary><b>Verified &mdash; ' + v.length + ' of ' + r.glance.gatesTotal +
    '</b> <span class="t-muted">no need to re-check these</span></summary><ul class="vgrid">' +
    v.map(x => '<li><span class="dot ok"></span> ' + esc(x.plain.replace(/\?$/, '')) + '</li>').join('') +
    '</ul></details>';
}


/* ---- BUSINESS TILES - who is this, before you decide (underwriter feedback #3) ---- */
function bizTiles(m, r){
  const g = r.glance;
  const anyFail = (r.blockers || []).some(b => b.state === 'FAIL');
  const t = (n, l, cls) => '<div class="stat ' + (cls || '') + '"><div class="n">' + n +
    '</div><div class="l">' + l + '</div></div>';
  return '<div class="scoreboard">' +
    t(esc(m.mcc_description || ''), 'Business &middot; MCC ' + esc(m.mcc), 'txt') +
    t(money(Number(m.annual_payment_volume_usd)) + '<span class="muted">/yr</span>',
      'Volume &middot; avg ticket ' + money(Number(m.average_ticket_usd)), 'txt') +
    t('$' + g.spend.toFixed(2) + '<span class="muted"> of $' + g.ceiling.toFixed(2) + '</span>',
      'Verification spend', g.spend <= 5.00 ? 'ok' : 'warn') +
    t(g.gatesPassed + '<span class="muted">/' + g.gatesTotal + '</span>', 'Checks passed',
      g.gatesPassed === g.gatesTotal ? 'ok' : anyFail ? 'danger' : 'warn') +
    t(g.score, 'Score / 100', g.score >= g.threshold ? 'ok' : 'warn') +
    '</div>';
}

/* ---- THE VERIFICATION TABLE - one table, failures first, five-second scan
   (underwriter feedback #2). Replaces the prose stack that said the same
   things four ways. Gate ids are shown at the user's request - this table is
   the traceability view; humanEvidence still does the plain English. ---- */
function verificationTable(m, r){
  const tools = TOOL_EVIDENCE[m.application_id] || [];
  const gates = evaluateGates(m, tools);
  const byGate = {}; (r.blockers || []).forEach(b => byGate[b.gate] = b);
  const order = { FAIL: 0, INCOMPLETE: 1, PASS: 2 };
  const rows = Object.entries(gates).sort((a, b) => order[a[1]] - order[b[1]]);
  const gateRow = (g, st) => {
    const b = byGate[g];
    const ev = tools.filter(t => t.hard_gate === g);
    let insight;
    if (st === 'PASS')
      insight = passDetail(ev);   // returns HTML
    else if (b){
      const srcs = [];
      for (const t of ev){ const n = sourceName(t); if (srcs.indexOf(n) === -1) srcs.push(n); }
      insight = esc(b.human) +
        (srcs.length ? '<div class="t-muted">Checked: ' + esc(srcs.join('; ')) + '</div>' : '') +
        '<div class="t-muted">' + esc(b.whoLabel) + '.</div>';
    } else
      insight = '<span class="t-muted">no evidence recorded for this check</span>';
    // Three labels only, so the column scans in a second. The engine keeps the
    // FAIL / INCOMPLETE distinction internally - it decides the escalation lane.
    return '<tr><td class="mono t-muted">' + esc(g) + '</td><td class="t-2">' + esc(GATE_PLAIN[g] || '') +
      '</td><td>' + (st === 'PASS' ? badge('PASS','ok') : badge('FAIL','danger')) +
      '</td><td class="t-2">' + insight + '</td></tr>';
  };
  // Corroborating observations sit between the open items and the passes:
  // signal-bearing, but never a gate. REVIEW is deliberately mild amber.
  let obsRows = '';
  for (const t of tools){
    if (t.hard_gate) continue;
    const codes = t.reason_codes || [];
    const flagged = codes.filter(c => FRAUD_CODES[c]);
    if (t.tool_name !== 'merchant_web_presence_reviews' && !flagged.length) continue;
    const R = t.structured_result || {};
    let insight, chip;
    if (flagged.length){
      insight = flagged.map(c => FRAUD_CODES[c].plain).join(' ');
      chip = badge('REVIEW','warn');
    } else if (t.result_status === 'Success'){
      insight = (R.rating ? R.rating + ' stars across ' + R.review_count + ' reviews; listing ' +
        (R.listing_age_months || '?') + ' months old.' : 'Consistent public presence.') +
        (codes.length ? ' ' + humanEvidence(t) : '');
      chip = badge('PASS','ok');
    } else {
      // Not a gate, so it can never fail the application - it wants a look.
      insight = humanEvidence(t);
      chip = badge('REVIEW','warn');
    }
    obsRows += '<tr><td class="mono t-muted">' + esc(t.tool_name) + '</td><td class="t-2">' +
      esc(t.verification_question || '') + '</td><td>' + chip + '</td><td class="t-2">' + esc(insight) + '</td></tr>';
  }
  let h = '<div class="h4">Verification checks &mdash; failures first</div>' +
    '<div class="scrollx"><table class="tbl vtable"><tr><th>Check</th><th>Question</th>' +
    '<th>Status</th><th>Insight / action</th></tr>';
  for (const [g, st] of rows.filter(([, st]) => st !== 'PASS')) h += gateRow(g, st);
  h += obsRows;
  for (const [g, st] of rows.filter(([, st]) => st === 'PASS')) h += gateRow(g, st);
  h += '</table></div>';
  // One footnote instead of a soup of counts (underwriter feedback #4).
  h += '<p class="t-muted">' + Object.keys(gates).length + ' checks are active for this application under ' +
    esc(r.glance.profile) + '. The count varies by design: the thin-file profile adds a principal ' +
    'financial-responsibility check (VP-6.4), and the internal-relationship check applies only where a ' +
    'prior deposit relationship exists (RP-1).</p>';
  return h;
}

/* ---- which system each check consults. Synthetic prototype: the systems are
   named so an underwriter can see WHERE evidence came from; every result in
   this build is fabricated, and no real record was queried. ---- */
const TOOL_SOURCE = {
  identity_verification: 'Identity bureau records',
  synthetic_identity_screen: 'Social Security issuance and death-master file',
  phone_possession_link: 'Carrier line ownership and tenure records',
  device_session_risk: 'Device intelligence network',
  email_risk: 'Email reputation and breach-exposure service',
  business_registration_lookup: 'Secretary of State corporate registry',
  business_registration_variation_search: 'Registry name-variation, DBA and neighbouring-jurisdiction search',
  business_active_status: 'Secretary of State standing and status feed',
  applicant_business_relationship: 'Registry officer and control-person records',
  business_address_verification: 'Delivery-point validation and commercial tenancy records',
  mcc_activity_consistency: 'Merchant category classification reference',
  sanctions_screening: 'OFAC and consolidated sanctions screening lists',
  negative_merchant_history: 'Terminated-merchant industry file',
  bank_account_ownership: 'Bank account ownership verification network',
  internal_deposit_relationship_provenance: 'Internal deposit system of record',
  deposit_behavioral_profile: 'Internal deposit transaction history',
  cross_application_identity_linkage: 'Internal application velocity index',
  specialist_entity_verification: 'Specialist entity verification vendor',
  gleif_lei_registry_lookup: 'GLEIF global LEI registry',
  rdap_domain_age: 'RDAP domain registration records',
  fdic_institution_verification: 'FDIC institution directory',
  merchant_web_presence_reviews: 'Public business listings and customer reviews'
};
function sourceName(t){
  return TOOL_SOURCE[t.tool_name] || t.tool_name.replace(/_/g, ' ');
}

/* ---- what a passing check actually found: the system consulted, then the
   finding it returned. Returns HTML, so the caller must not escape it. ---- */
function passDetail(ev){
  const bits = [];
  for (const t of ev){
    if (t.result_status !== 'Success') continue;
    const R = t.structured_result || {};
    const parts = [];
    for (const [k, v] of Object.entries(R)){
      if (v === null || typeof v === 'object' || v === '' || parts.length >= 3) continue;
      if (v === true) parts.push(k.replace(/_/g, ' '));
      else if (v === false) parts.push('no ' + k.replace(/_/g, ' '));
      else parts.push(k.replace(/_/g, ' ') + ' ' + v);
    }
    bits.push('<b>' + esc(sourceName(t)) + '</b> &mdash; ' +
      esc(parts.length ? parts.join(' \u00b7 ') : 'checked, no exception returned'));
  }
  return bits.join('<br>') || '<span class="t-muted">satisfied by evidence already on file</span>';
}

/* ---- WHAT TO DO NEXT, compact - titles carry the action, one line each ---- */
function actionsStrip(r, m){
  // Document requests live in the decision card's table - repeating them here
  // is exactly the duplication the underwriter flagged.
  const acts = nextActions(r, m).filter(a => a[0] !== 'Request from the merchant');
  if (!acts.length) return '';
  let h = '<div class="h4">What to do next</div><ul>';
  for (const a of acts){
    const first = a[1].split(/(?<=\.)\s/)[0];
    h += '<li class="t-2"><b>' + esc(a[0]) + '</b> &mdash; <span class="t-muted">' + esc(first) + '</span>' +
         (a[2] ? ' ' + a[2] : '') + '</li>';
  }
  return h + '</ul>';
}

/* ---- SU-8: the underwriter-ordered comprehensive report, simulated (#7).
   The $10 spend is the underwriter's call, outside the agent's budget -
   VP-9.5/9.6 restrain the agent, not the human. Everything is generated
   locally: no vendor exists, no real money moves. ---- */
// Re-render without losing the reader's place: record every scroll position,
// rebuild, put them back. Used wherever a click should not jump the page.
function renderKeepScroll(){
  const tops = [...document.querySelectorAll('.col')].map(c => c.scrollTop);
  const wy = window.scrollY;
  render();
  [...document.querySelectorAll('.col')].forEach((c, i) => { if (tops[i] != null) c.scrollTop = tops[i]; });
  window.scrollTo(0, wy);
}

const DEEP = {};   // application_id -> { status, report, summary, words }
function orderDeepReport(id){
  DEEP[id] = { status: 'running' };
  renderKeepScroll();
  setTimeout(() => {
    const m = MERCHANTS.find(x => x.application_id === id);
    const report = buildDeepReport(m);
    DEEP[id] = { status: 'done', report, words: report.split(/\s+/).length,
                 summary: deepSummary(m, RESULTS[id] || simulateCase(m)) };
    renderKeepScroll();
  }, 1600);
}
function buildDeepReport(m){
  const id = m.application_id, tools = TOOL_EVIDENCE[id] || [];
  const has = c => tools.some(t => (t.reason_codes || []).indexOf(c) !== -1);
  const seed = id.split('').reduce((a, c) => a + c.charCodeAt(0), 0);
  const n = (salt, mod, min) => min + ((seed * 31 + salt * 17) % mod);
  const fake  = has('no_filing_found_exact_legal_name');
  const deep  = has('opened_under_superseded_idv_standard_RP-4');
  const imper = has('registry_lists_different_officer') || has('applicant_not_named_in_registry_role');
  const lienCt = fake ? 0 : n(3, 3, 0);
  const yrs = Math.max(1, Math.round((Date.now() - new Date(m.formation_date).getTime()) / 3.15e10));
  const L = [];
  L.push('SIMULATED COMPREHENSIVE BACKGROUND REPORT');
  L.push('Generated locally for this prototype. No third-party call was made and no real');
  L.push('records were consulted. Every entity, filing and finding below is synthetic.');
  L.push('');
  L.push('Subject: ' + m.business_legal_name + (m.dba ? ' (DBA ' + m.dba + ')' : ''));
  L.push('Applicant of record: ' + m.applicant_full_name + ' (' + m.applicant_claimed_role + ', claimed)');
  L.push('Report sections: 9 | Reference: SIM-' + seed + '-' + id.slice(-4));
  L.push('');
  L.push('SECTION 1 - ENTITY SNAPSHOT');
  L.push(fake
    ? 'No active or inactive registration could be located for the subject name in the stated jurisdiction (' + m.jurisdiction + ') or in any of 52 jurisdictions searched, including approved name variations and the stated DBA. The stated formation date of ' + m.formation_date + ' could not be corroborated by any filing.'
    : m.entity_type + ' organised in ' + m.jurisdiction + ', formation date ' + m.formation_date + ' corroborated by the initial filing. Registered agent of record on file. Status: active, no administrative dissolution events in ' + yrs + ' year(s) of record.');
  L.push('');
  L.push('SECTION 2 - REGISTRATION AND FILINGS HISTORY');
  L.push(fake
    ? 'Zero filings located. No annual report, no amendment, no assumed-name certificate. A trade operating at the stated volume (' + money(Number(m.annual_payment_volume_usd)) + '/yr claimed) would ordinarily leave a filings trail.'
    : (1 + yrs) + ' filings on record: initial formation, ' + yrs + ' annual report(s). All filed on time. No amendments to control persons' + (imper ? ' - control persons on file do NOT include the applicant of record.' : '.'));
  L.push('');
  L.push('SECTION 3 - UCC FILINGS AND LIENS');
  L.push(lienCt === 0
    ? 'No UCC financing statements and no tax liens located against the subject or its principals.'
    : lienCt + ' UCC financing statement(s) located, all equipment-finance in the ordinary course, none terminated for default: ' +
      Array.from({length: lienCt}, (_, i) => 'UCC-' + (100000 + seed * (i + 3)) + ' (secured party: ' +
        ['First Commercial Equipment Finance','Meridian Leasing Co','Cascade Capital Partners'][i % 3] + ')').join('; ') + '.');
  L.push('');
  L.push('SECTION 4 - JUDGMENTS AND BANKRUPTCIES');
  L.push('No civil judgments, no bankruptcy petitions, no pending litigation located against the entity or its principals in the jurisdictions searched.');
  L.push('');
  L.push('SECTION 5 - ADVERSE MEDIA');
  L.push(deep
    ? 'No adverse media located. Note for the reviewer: the subject also has no NEUTRAL media, no trade press, no local coverage and no directory footprint across the claimed operating period - an absence pattern consistent with a recently assembled identity rather than a quiet business.'
    : 'No adverse media located across national and regional sources for the entity, the DBA, or the principals.');
  L.push('');
  L.push('SECTION 6 - BUSINESS NETWORK AND SHARED IDENTIFIERS');
  L.push(deep
    ? 'The settlement account, applicant phone and applicant email each intersect with identifiers on 2 other merchant applications submitted in the trailing 90 days under different business names. This matches the velocity linkage already flagged by the cascade (RP-8) and extends it: the shared elements also appear on 1 dormant entity registered 7 weeks ago.'
    : imper
      ? 'The entity\'s registered network (officers, agents, shared addresses) is stable and long-standing. The applicant of record does not appear anywhere in that network.'
      : 'Officer and agent network is stable. ' + n(7, 3, 1) + ' related entit(ies) share the registered agent, all routine.');
  L.push('');
  L.push('SECTION 7 - PROPERTY AND ADDRESS HISTORY');
  L.push(has('address_is_residential_not_commercial_registered')
    ? 'The stated business address is a residential unit with no commercial tenancy on record. No prior commercial address was located for the subject.'
    : 'Stated address corroborated as commercial. ' + n(11, 3, 1) + ' prior address(es) on record, all in-jurisdiction, longest tenancy ' + n(13, 48, 12) + ' months.');
  L.push('');
  L.push('SECTION 8 - LICENSES AND PERMITS');
  L.push(fake
    ? 'No business license, seller\'s permit or trade registration located in the stated jurisdiction.'
    : 'General business license current in ' + m.jurisdiction + '. No revocations or lapses on record.');
  L.push('');
  L.push('SECTION 9 - RISK INDICATORS SUMMARY');
  L.push((fake || deep || imper)
    ? 'Indicators present. See sections ' + (fake ? '1, 2, 8' : deep ? '5, 6' : '2, 6') + '. Findings corroborate, and do not replace, the cascade evidence. This report makes no recommendation.'
    : 'No independent risk indicators located. This report makes no recommendation.');
  // Record detail and the source appendix are what make a real report long -
  // and what make the summary worth paying for.
  if (!fake){
    L.push('');
    L.push('SECTION 2a - FILING RECORD DETAIL');
    for (let i = 0; i <= yrs; i++){
      const y = new Date(m.formation_date).getFullYear() + i;
      L.push('  ' + y + '-' + String(1 + n(i * 5, 12, 0)).padStart(2, '0') + '-' +
        String(1 + n(i * 7, 27, 0)).padStart(2, '0') + '  ' +
        (i === 0 ? 'Initial formation filing' : 'Annual report ' + y) +
        '  | accepted | fee paid | document SIM-DOC-' + (seed * (i + 2)) +
        ' | filed by registered agent of record | no exceptions noted');
    }
    L.push('');
    L.push('SECTION 7a - ADDRESS RECORD DETAIL');
    for (let i = 0; i < n(21, 3, 1); i++)
      L.push('  Address record ' + (i + 1) + ': commercial tenancy, ' + m.jurisdiction +
        ', verified against carrier delivery-point data and county assessor class code; tenancy ' +
        n(23 + i, 40, 8) + ' months; no forwarding order on file; no co-registered entities at unit level' +
        (i === 0 ? ' (current stated address)' : ' (prior)') + '.');
  }
  L.push('');
  L.push('APPENDIX A - SOURCES SEARCHED (' + (fake ? 52 : 47) + ')');
  const SRC = ['Secretary of State corporate registry (stated jurisdiction)',
    'Secretary of State registries, neighbouring jurisdictions (4)',
    'Federal tax-lien index','State tax-lien index','County recorder deeds and liens',
    'UCC central filing index','UCC county-level filings','US Bankruptcy Courts (PACER-equivalent)',
    'Civil judgment index, state courts','Civil judgment index, federal courts',
    'National adverse-media corpus, English-language','Regional and trade press archive',
    'Business license and permit registries','Seller\'s-permit and tax registration records',
    'Professional license boards','Assumed-name / DBA registries','Trademark register',
    'Corporate officer and director cross-index','Registered-agent cross-index',
    'Shared-address entity cross-index','Telephone carrier line-type and tenure records',
    'Email-domain age and reputation services','Postal delivery-point validation',
    'County assessor property class records','Commercial tenancy databases',
    'Business directory aggregators (6 sources)','Consumer review platforms (3 sources)',
    'Social business-profile platforms (4 sources)','Charity and nonprofit registries',
    'Import/export trade records','Franchise disclosure registries','Fictitious-name gazettes'];
  for (const src of SRC) L.push('  - ' + src + ': searched, ' +
    (fake ? 'no subject record located' : 'records consistent with the sections above'));
  L.push('');
  L.push('END OF SIMULATED REPORT - generated locally, no third-party call, no real records.');
  return L.join('\n');
}
function deepSummary(m, r){
  const tools = TOOL_EVIDENCE[m.application_id] || [];
  const has = c => tools.some(t => (t.reason_codes || []).indexOf(c) !== -1);
  const fake  = has('no_filing_found_exact_legal_name');
  const deep  = has('opened_under_superseded_idv_standard_RP-4');
  const imper = has('registry_lists_different_officer') || has('applicant_not_named_in_registry_role');
  const out = [];
  out.push(fake ? 'Registration: NO filing found in 52 jurisdictions, no license, no filings trail - corroborates the cascade\'s no-match, at report depth.'
                : 'Registration: filing corroborated, in good standing, annual reports on time.');
  out.push('Liens and judgments: nothing located against the entity or principals' + (fake ? ' (nothing exists to attach to).' : '.'));
  if (deep) out.push('Network: the account, phone and email intersect with 2 other recent applications AND a dormant 7-week-old entity - extends the RP-8 velocity finding.');
  if (deep) out.push('Media: zero footprint of any kind across the claimed operating period - consistent with an assembled identity, not a quiet business.');
  if (imper) out.push('Control: the entity is healthy, but its control persons do not include the applicant - consistent with the impersonation signals.');
  if (!fake && !deep && !imper) out.push('Adverse media and network: clean and stable.');
  const kind = r.kind || '';
  out.push(kind === 'FRAUD REVIEW'
    ? 'Bottom line: corroborates the potential-fraud referral. Nothing in the report cures the contradiction.'
    : kind === 'EVIDENCE GAP'
      ? 'Bottom line: nothing adverse. Supports pending for the named documents rather than denying.'
      : kind === 'EXPOSURE ROUTING'
        ? 'Bottom line: nothing adverse. The open question remains exposure, not legitimacy.'
        : 'Bottom line: nothing adverse. Consistent with the fast-track recommendation.');
  return out;
}
function stepUpPanel(id){
  const d = DEEP[id];
  let h = '<div class="h4">Underwriter step-up</div>';
  if (!d)
    return h + '<p class="t-2">Need more than the checks above? A comprehensive third-party background report ' +
      'covers filings, liens, judgments, adverse media and the business network. The agent summarizes it; ' +
      'the full report stays attached for verification.</p>' +
      '<p><button class="btn" onclick="orderDeepReport(\'' + id + '\')">Order comprehensive report &mdash; $10.00 &middot; simulated</button> ' +
      '<span class="t-muted">SU-8: your call, outside the agent\'s budget</span></p>';
  if (d.status === 'running') return h + '<p class="thinking">Pulling the report and summarizing&hellip;</p>';
  h += '<div class="dcard"><p><b>AI summary of the comprehensive report</b> <span class="t-muted">' +
    d.words.toLocaleString() + ' words &middot; 9 sections &middot; $10.00 simulated &middot; SU-8</span></p><ul>';
  for (const b of d.summary) h += '<li class="t-2">' + esc(b) + '</li>';
  h += '</ul><details><summary><b>Read the full report</b> <span class="t-muted">unaltered, for verification</span></summary>' +
    '<div class="well mono t-2" style="white-space:pre-wrap">' + esc(d.report) + '</div></details>';
  h += '<p class="t-muted">A summary is an aid; the report is the record (SU-8.3). In live mode this summary ' +
    'would be one model call; here it is simulated like every vendor in this prototype, and cost no real money.</p></div>';
  return h;
}

/* ---- the assessment body for the selected case ---- */
function stage(n, label, sub){
  return '<div class="stage" data-n="' + n + '">' + label + '</div>' +
         (sub ? '<p class="t-muted">' + sub + '</p>' : '');
}
// STAGE 2 - what the agent actually read before deciding
function contextHTML(id){
  const m = MERCHANTS.find(x => x.application_id === id);
  const ev = TOOL_EVIDENCE[id] || [], evts = eventsFor(id);
  const free = ev.filter(t => (Number(t.cost)||0) === 0).length;
  const live = ev.filter(t => t.source_type === 'live_public_source').map(t => t.tool_name);
  let h = '<ul>';
  h += '<li><b>' + ev.length + ' tool records</b> for this application, each under the Standard Tool Contract ' +
       '<span class="t-muted">(' + free + ' free, called first under VP-9.2)</span></li>';
  if (live.length) h += '<li><b>Live public sources:</b> <span class="mono t-2">' + esc(live.join(', ')) + '</span></li>';
  h += '<li><b>policies/verification_policy_v1.md</b> <span class="t-muted">' +
       POLICIES['verification_policy_v1.md'].length.toLocaleString() + ' chars, ' +
       Object.keys(POLICY_INDEX).length + ' rule IDs indexed</span></li>';
  h += '<li><b>policies/step_up_policy_v1.md</b> <span class="t-muted">approved merchant-request templates</span></li>';
  h += '<li><b>' + (evts.length || 'no') + ' application events</b> <span class="t-muted">ordered field entry, used to spot changes that stale earlier evidence</span></li>';
  h += '</ul><p class="t-muted">The agent may use only this. It may not fill a gap from general knowledge (VP-12.6).</p>';
  if (evts.length){
    h += '<details><summary>Show the event stream</summary><ol>';
    for (const e of evts) h += '<li class="mono t-2">' + esc(e.event_type) +
      (e.field ? ' &middot; ' + esc(e.field) : '') + (e.value !== undefined ? ' = ' + esc(JSON.stringify(e.value)) : '') + '</li>';
    h += '</ol></details>';
  }
  return h;
}
// STAGE 3 - what it chose and why
function decisionHTML(id){
  const r = RESULTS[id];
  if (!r) return '<p class="t-muted">Not run yet.</p>';
  if (r.status === 'RUNNING') return '<p class="thinking">Agent is working&hellip;</p>';
  if (r.status === 'ERROR') return '<div class="error-note"><b>Could not run.</b> ' + esc(r.error) + '</div>';
  const m = MERCHANTS.find(x => x.application_id === id);
  const policy = simulateCase(m);
  let h = '';
  if (r.mode === 'live'){
    const p = parseAgentOutput(r.raw);
    if (!p.ok) return '<div class="error-note"><b>Agent output did not match format.</b> Found ' +
      Object.keys(p.fields).length + ' of ' + FIELD_ORDER.length + ' fields.</div><div class="well">' + esc(r.raw) + '</div>';
    const agrees = (p.fields.RECOMMENDATION||'').toUpperCase().indexOf(policy.headline.split(' ')[0]) !== -1;
    h += '<p>' + verdictBadge(policy.headline, policy.kind) + ' <span class="t-muted">live agent &middot; ' + esc(MODEL) + ' &middot; ' + esc(r.ts) + '</span></p>';
    h += agrees ? '<p class="t-ok"><b>Independent policy check agrees.</b></p>'
                : '<div class="error-note"><b>DISAGREEMENT &mdash; do not accept without review.</b> Agent said &ldquo;' +
                  esc(p.fields.RECOMMENDATION) + '&rdquo;; policy engine says &ldquo;' + esc(policy.headline) + '&rdquo;.</div>';
    h += glanceStrip(policy.glance);
    h += '<div class="h4">Why, in the agent&rsquo;s words</div><p class="t-2">' + esc(p.fields.WHY||'(none)') + '</p>';
    const claimed = extractPolicyIds(r.raw), fake = claimed.filter(x => !verifyPolicyId(x));
    h += rulesBlock(policy.rules) + citationTags(claimed, []);
    h += fake.length ? '<div class="error-note">Agent cited ' + fake.length + ' section(s) that do not exist: ' + esc(fake.join(', ')) + '.</div>'
                     : '<p class="t-ok">All ' + claimed.length + ' cited sections were found in the policy files.</p>';
    return h;
  }
  const f = r.fields;
  h += '<p>' + verdictBadge(r.headline, r.kind) + ' <span class="t-muted">simulated policy engine &middot; $0.00 &middot; ' + esc(r.ts) + '</span></p>';
  h += glanceStrip(r.glance);
  h += '<div class="h4">Why</div><p class="t-2">' + esc(f.WHY) + '</p>';
  if (f.RELATIONSHIP_PROVENANCE && f.RELATIONSHIP_PROVENANCE.indexOf('none') !== 0)
    h += '<div class="h4">Existing bank relationship</div><p class="t-2">' + esc(f.RELATIONSHIP_PROVENANCE) + '</p>';
  h += rulesBlock(r.rules) + citationTags(r.citedPolicy, r.citedRecords);
  return h;
}
// STAGE 4 - the inspectable output a human judges
function evidenceHTML(id){
  const r = RESULTS[id];
  if (!r || r.status !== 'OK' && r.mode === 'live') { /* fallthrough */ }
  const m = MERCHANTS.find(x => x.application_id === id);
  const policy = simulateCase(m);
  const live = r.mode === 'live';
  const p = live ? parseAgentOutput(r.raw) : null;
  const f = live && p.ok ? p.fields : policy.fields;
  let h = '<details class="sub"><summary><b>Full evidence and audit trail</b> ' +
          '<span class="t-muted">what was checked, what it cost, and the rules applied</span></summary>';
  h += '<div class="h4">Context the agent read</div>' + contextHTML(id);
  h += '<div class="h4">Scores and thresholds</div>' + glanceStrip(policy.glance) +
       scoreTable(policy.fields.CONFIDENCE_SCORE);
  h += '<div class="h4">Gate by gate</div>' + gatesTable(policy.fields.HARD_GATES);
  h += '<div class="h4">Every check, in order</div>' + traceTable(policy.fields.CASCADE_TRACE);
  h += '<div class="h4">Cost against budget</div><p class="t-2">' + esc(policy.fields.COST) + '</p>';
  h += nextBest(policy, m);
  h += rulesBlock(policy.rules);
  h += live ? citationTags(extractPolicyIds(r.raw), []) : citationTags(policy.citedPolicy, policy.citedRecords);
  h += '<div class="h4">All 15 labelled fields</div>' + fieldRows(f, live);
  if (live) h += '<div class="h4">Raw agent reply</div><div class="well">' + esc(r.raw) + '</div>' +
                 '<p class="t-muted">Tokens: ' + esc(r.usage) + '</p>';
  return h + '</details>';
}
function outputHTML(id){
  const r = RESULTS[id];
  if (!r || r.status === 'RUNNING' || r.status === 'ERROR') return '';
  const m = MERCHANTS.find(x => x.application_id === id);
  const policy = simulateCase(m);
  const live = r.mode === 'live';
  const p = live ? parseAgentOutput(r.raw) : null;
  if (live && !p.ok) return '';
  let h = verifiedBlock(policy.verified, policy.glance.gatesTotal) +
          blockersBlock2(policy.blockers) + decisionGuide(policy, m);
  h += '<details class="sub"><summary><b>Audit trail</b> &mdash; gates, score, every check, all 15 labelled fields</summary>' +
       '<div class="h4">Gate by gate</div>' + gatesTable(policy.fields.HARD_GATES) +
       '<div class="h4">Score line by line</div>' + scoreTable(policy.fields.CONFIDENCE_SCORE) +
       '<div class="h4">Every check, in order</div>' + traceTable(policy.fields.CASCADE_TRACE) +
       '<div class="h4">Cost</div><p class="t-2">' + esc(policy.fields.COST) + '</p>' +
       '<div class="h4">Step-up</div><p class="t-2">' + esc(policy.fields.STEP_UP) + '</p>' +
       '<div class="h4">All 15 labelled fields</div>' + fieldRows(live ? p.fields : policy.fields, live);
  if (live) h += '<div class="h4">Raw reply</div><div class="well">' + esc(r.raw) + '</div>' +
                 '<p class="t-muted">Tokens: ' + esc(r.usage) + '</p>';
  return h + '</details>';
}
function renderResult(id){ render(); }

/* ---- panels ---- */
/* ---- case list: status flag, filter, search (prompt 12) ---- */
let FILTER = 'all', QUERY = '';
function setFilter(f){ FILTER = f; render(); }
function setQuery(v){ QUERY = v.toLowerCase(); renderCasesOnly(); }

function caseState(id){
  const d = DECISIONS[id], r = RESULTS[id];
  if (d) return { key:d.action, badge:decisionBadge(d.action),
    flag: d.action==='APPROVED'?'s-ok':d.action==='DENIED'?'s-danger':'s-warn' };
  if (r && r.status === 'ERROR') return { key:'ERROR', badge:badge('ERROR','danger'), flag:'s-danger' };
  // Without r.kind this fell back to the generic referral label, so the list and
  // the decision card disagreed on the same case.
  if (r && r.headline) return { key:'AWAITING', badge:verdictBadge(r.headline, r.kind),
    flag: r.headline==='FAST-TRACK RECOMMENDED'?'s-ok':r.headline==='MANUAL UNDERWRITING REQUIRED'?'s-warn':'s-danger' };
  return { key:'NOT RUN', badge:badge('NOT RUN','neutral'), flag:'s-none' };
}
function matchesFilter(id){
  const st = caseState(id).key;
  if (FILTER === 'all') return true;
  if (FILTER === 'awaiting') return st === 'AWAITING';
  if (FILTER === 'decided')  return ['APPROVED','PENDED','DENIED','EDITED'].indexOf(st) !== -1;
  if (FILTER === 'notrun')   return st === 'NOT RUN';
  if (FILTER === 'eval')     return !!evalCaseFor(id);
  if (FILTER === 'ft')  return !!(RESULTS[id] && RESULTS[id].headline === 'FAST-TRACK RECOMMENDED');
  if (FILTER === 'ref') return !!(RESULTS[id] && (RESULTS[id].headline === 'REFER TO UNDERWRITER' ||
                                                  RESULTS[id].headline === 'INSUFFICIENT EVIDENCE'));
  if (FILTER === 'man') return !!(RESULTS[id] && RESULTS[id].headline === 'MANUAL UNDERWRITING REQUIRED');
  return true;
}
function visibleCases(){
  return MERCHANTS.filter(m => {
    if (!matchesFilter(m.application_id)) return false;
    if (!QUERY) return true;
    const hay = (m.application_id + ' ' + m.business_legal_name + ' ' + m.applicant_full_name + ' ' +
                 m.mcc_description + ' ' + m.jurisdiction).toLowerCase();
    return hay.indexOf(QUERY) !== -1;
  });
}
function filterBar(){
  const counts = {
    all: MERCHANTS.length,
    awaiting: MERCHANTS.filter(m => caseState(m.application_id).key === 'AWAITING').length,
    decided: MERCHANTS.filter(m => ['APPROVED','PENDED','DENIED','EDITED']
                .indexOf(caseState(m.application_id).key) !== -1).length,
    notrun: MERCHANTS.filter(m => caseState(m.application_id).key === 'NOT RUN').length,
    eval: MERCHANTS.filter(m => evalCaseFor(m.application_id)).length };
  const c = (k, label) => '<span class="chip' + (FILTER===k?' on':'') + '" onclick="setFilter(\'' + k + '\')">' +
    label + ' ' + counts[k] + '</span>';
  return '<input type="search" id="caseSearch" placeholder="Search name, ID, MCC, state" ' +
      'value="' + esc(QUERY) + '" oninput="setQuery(this.value)">' +
    '<div class="filters">' + c('all','All') + c('notrun','Not run') + c('awaiting','Awaiting') +
      c('decided','Decided') + c('eval','Eval') + '</div>';
}
function caseCards(){
  const list = visibleCases();
  if (!list.length) return '<p class="t-muted">No cases match. Clear the search or pick All.</p>';
  let h = '';
  for (const m of list){
    const st = caseState(m.application_id), ec = evalCaseFor(m.application_id);
    h += '<div class="case-card ' + st.flag + (SELECTED===m.application_id?' active':'') +
      '" onclick="selectCase(\'' + m.application_id + '\')">' +
      '<div class="row1"><span class="id">' + esc(m.application_id) + '</span>' +
        (ec ? '<span class="id">' + esc(ec.case_id) + '</span>' : '') + '</div>' +
      '<div class="title">' + esc(m.business_legal_name) + '</div>' +
      st.badge + '</div>';
  }
  return h;
}

/* ---- demo chips: every eval case, one click, labelled by what it tests (prompt 14) ---- */
const DEMO_LABELS = {
  'E-01': 'Clean merchant',
  'E-02': 'New business',
  'E-03': 'Synthetic identity',
  'E-04': 'Impersonation',
  'E-05': 'Missing data',
  'E-06': 'Fake business',
  'E-07': 'Worth the spend',
  'E-08': 'Deep fraud',
  'E-09': 'Too much exposure'
};
function demoCases(){
  return EVAL_CASES.map(e => ({
    caseId: e.case_id, appId: e.application_id,
    label: DEMO_LABELS[e.case_id] || e.case_name,
    tests: e.tests, expected: e.expected_outcome
  })).filter(d => MERCHANTS.some(m => m.application_id === d.appId));
}
function loadDemo(appId){
  SELECTED = appId;
  render();
  const col = document.querySelector('.col-main');
  if (col) col.scrollTop = 0;
}
function demoStrip(){
  const d = demoCases();
  if (!d.length) return '';
  return '<details class="demobox" open><summary>Demo cases &mdash; ' + d.length +
    ' <span class="t-muted">one click, no typing</span></summary><div class="filters demo">' +
    d.map(x => '<span class="chip demochip' + (SELECTED===x.appId?' on':'') +
      '" title="' + esc(x.caseId + ' - ' + x.tests + ' Expected: ' + x.expected) +
      '" onclick="loadDemo(\'' + x.appId + '\')">' + esc(x.label) + '</span>').join('') +
    '</div></details>';
}

function casesPanel(){
  const shown = visibleCases().length;
  return '<div class="panel"><div class="panel-head">Cases &mdash; ' + shown +
    (shown !== MERCHANTS.length ? ' of ' + MERCHANTS.length : '') + '</div>' +
    '<div class="panel-body" id="casesBody">' + demoStrip() + filterBar() + caseCards() + '</div></div>';
}
function renderCasesOnly(){
  const el = document.getElementById('casesBody');
  if (!el) return render();
  const pos = el.scrollTop;
  el.innerHTML = demoStrip() + filterBar() + caseCards();
  el.scrollTop = pos;
  const inp = document.getElementById('caseSearch');
  if (inp){ inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
}
let QSHOWALL = false;
function toggleQueueAll(){ QSHOWALL = !QSHOWALL; render(); }

// One outcome, one name. The badge and the queue must never disagree.
function outcomeWord(r){
  if (!r) return '';
  if (r.headline === 'FAST-TRACK RECOMMENDED') return 'fast-track recommended';
  if (r.headline === 'MANUAL UNDERWRITING REQUIRED') return 'manual underwriting';
  if (r.kind === 'FRAUD REVIEW') return 'needs review - potential fraud';
  if (r.headline === 'INSUFFICIENT EVIDENCE') return 'needs review - insufficient evidence';
  return 'refer to underwriter';
}
function logPanel(){
  let waiting = MERCHANTS.filter(m => RESULTS[m.application_id] && !DECISIONS[m.application_id]);
  if (FILTER === 'ft' || FILTER === 'ref' || FILTER === 'man')
    waiting = waiting.filter(m => matchesFilter(m.application_id));
  let h = '<div class="panel"><div class="panel-head">Your queue</div><div class="panel-body">';
  h += sweepHTML();
  if (waiting.length){
    h += '<div class="h4">Needs a decision &mdash; ' + waiting.length + '</div><ul class="openlist">';
    for (const m of waiting.slice(0, QSHOWALL ? waiting.length : 8))
      h += '<li><a class="qlink" onclick="selectCase(\'' + m.application_id + '\')">' +
        esc(m.business_legal_name) + '</a><div class="t-muted">' +
        esc(outcomeWord(RESULTS[m.application_id])) + '</div></li>';
    h += '</ul>';
    if (waiting.length > 8)
      h += '<p><a class="qlink" onclick="toggleQueueAll()">' +
        (QSHOWALL ? 'show fewer' : 'and ' + (waiting.length - 8) + ' more &mdash; show all') + '</a></p>';
  } else if (RUN_LOG.length){
    h += '<p class="t-ok">Nothing waiting on you.</p>';
  }
  // Same treatment as "Needs a decision": decided cases move down here, out of
  // the waiting list, styled identically. One entry per application.
  const decidedApps = MERCHANTS.filter(m => DECISIONS[m.application_id]);
  if (decidedApps.length){
    h += '<div class="h4">Decisions made &mdash; ' + decidedApps.length + '</div><ul class="openlist">';
    for (const m of decidedApps){
      const d = DECISIONS[m.application_id];
      h += '<li><a class="qlink" onclick="selectCase(\'' + m.application_id + '\')">' +
        esc(m.business_legal_name) + '</a><div class="t-muted">' +
        esc(d.action.toLowerCase()) + ' &middot; Kunal Vasavada &middot; ' + esc(d.ts) + '</div></li>';
    }
    h += '</ul>';
  }
  return h + '</div></div>';
}
function settingsHTML(){
  const k = getKey();
  return '<div class="panel"><div class="panel-head">Settings</div>' +
    '<details><div class="panel-body">' +
    '<p class="t-muted">Your API key is stored in this browser only. It is never written into index.html.</p>' +
    '<input type="password" id="keyInput" placeholder="sk-ant-..." autocomplete="off" spellcheck="false">' +
    '<p><button class="btn primary" onclick="saveKey()">Save key</button> ' +
    '<button class="btn" onclick="clearKey()">Clear</button></p>' +
    '<p>' + (k ? badge('KEY SAVED','ok') + ' <span class="t-muted mono">' + esc(maskKey(k)) + '</span>'
               : badge('NO KEY','neutral')) + '</p>' +
    '<div class="h4">Run mode</div>' +
    '<p><label><input type="radio" name="mode" ' + (getMode()==='sim'?'checked':'') +
      ' onchange="setMode(\'sim\')"> <b>Simulation</b> <span class="t-muted">policy engine, free</span></label></p>' +
    '<p><label><input type="radio" name="mode" ' + (getMode()==='live'?'checked':'') +
      ' onchange="setMode(\'live\')"> <b>Live agent</b> <span class="t-muted">' + esc(MODEL) + ', about $' +
      estimateCost(MERCHANTS[0]).usd.toFixed(2) + '/case</span></label></p>' +
    '<details><summary><b>Show the system prompt</b> <span class="t-muted">' +
    'the exact instructions sent with every live call</span></summary>' +
    '<div class="well mono t-2">' + esc(SYSTEM_PROMPT) + '</div></details>' +
    '</div></details></div>';
}
// ---------- SKIN SWITCHER (prompt 13 - temporary, removed once locked) ----------
const SKIN_STORE = 'sentry_skin';
const SKINS = [
  { id:'ops',    name:'Operations', note:'dark, mission-control - internal ops teams and triage queues' },
  { id:'studio', name:'Studio',     note:'light, clean SaaS - business users, anything demoed in daylight' },
  { id:'term',   name:'Terminal',   note:'mono, green on black - developer and data audiences' }
];
function getSkin(){ return 'studio'; }   // locked
function setSkin(id){
  localStorage.setItem(SKIN_STORE, id);
  document.documentElement.setAttribute('data-skin', id);
  render();
}
function applySkin(){ document.documentElement.setAttribute('data-skin', getSkin()); }
const SKIN_LOCKED = true;    // prompt 13: LOCKED to Studio. Switcher removed.
function skinSwitcherSlot(){ return SKIN_LOCKED ? '' : skinSwitcher(); }
function skinSwitcher(){
  const cur = getSkin();
  return '<span class="viewtog">' + SKINS.map(sk =>
    '<span class="chip' + (cur===sk.id?' on':'') + '" title="' + esc(sk.note) +
    '" onclick="setSkin(\'' + sk.id + '\')">' + sk.name + '</span>').join('') + '</span>';
}

let VIEW = 'work';                       // 'work' = underwriter, 'loop' = stage-labelled demo
function setView(v){ VIEW = v; render(); }

// Every error names the cause and the next action. No dead ends.
function errorState(r, id){
  const nokey = r.kind === 'nokey' || /API key/i.test(r.error || '');
  const cors  = /Could not reach|CORS|Failed to fetch/i.test(r.error || '');
  let h = '<div class="error-note"><b>' + (nokey ? 'No API key saved.' : 'The run did not complete.') +
          '</b><div>' + esc(r.error || '') + '</div></div>';
  if (nokey)
    h += '<p>Two ways forward:</p><ul>' +
      '<li><b>Switch to the policy engine</b> &mdash; same rules, same evidence, costs nothing, no key needed. ' +
      '<button class="btn" onclick="setMode(\'sim\')">Use the policy engine</button></li>' +
      '<li><b>Add a key</b> &mdash; open Settings on the right, paste an Anthropic API key, then run again.</li></ul>';
  else if (cors)
    h += '<p class="t-2">If you opened this file by double-clicking, the browser may be blocking the request. ' +
         'The policy engine works either way.</p>' +
         '<p><button class="btn" onclick="setMode(\'sim\')">Use the policy engine</button> ' +
         '<button class="btn" onclick="runCase(\'' + id + '\')">Try again</button></p>';
  else
    h += '<p><button class="btn primary" onclick="runCase(\'' + id + '\')">Try again</button> ' +
         '<button class="btn" onclick="setMode(\'sim\')">Use the policy engine instead</button></p>';
  return h;
}


// ---------- EVALS VIEW (prompt 16) ----------
// Expected text is read verbatim from data/eval_cases.csv - the PRD row, not a paraphrase.
// Verdicts and notes are the underwriter's judgement, not the agent's, so they
// survive reload (prompt 17). Same localStorage pattern as the key, mode and skin.
const EVAL_STORE = 'sentry_eval_verdicts';
function loadVerdicts(){
  // A fresh browser shows the recorded verdicts from data/eval_verdicts.csv, so the
  // evidence travels with the file. Edits in this browser take over from there.
  try { return JSON.parse(localStorage.getItem(EVAL_STORE)) || JSON.parse(JSON.stringify(EVAL_SEED)); }
  catch(e){ return JSON.parse(JSON.stringify(EVAL_SEED)); }
}
function saveVerdicts(){
  try { localStorage.setItem(EVAL_STORE, JSON.stringify(EVAL_VERDICTS)); }
  catch(e){ /* storage full or disabled - the table still works for this session */ }
}
const EVAL_VERDICTS = loadVerdicts();   // case_id -> { verdict, note, at }

function setVerdict(caseId, v){
  const cur = EVAL_VERDICTS[caseId] || {};
  // Clicking the chosen verdict again clears it - a misclick must be undoable.
  EVAL_VERDICTS[caseId] = Object.assign({}, cur,
    { verdict: cur.verdict === v ? '' : v, at: new Date().toISOString() });
  saveVerdicts();
  render();
}
function setEvalNote(caseId, txt){
  EVAL_VERDICTS[caseId] = Object.assign({}, EVAL_VERDICTS[caseId] || {},
    { note: txt, at: new Date().toISOString() });
  saveVerdicts();   // deliberately no render(): re-rendering mid-type moves the cursor
}
function clearVerdicts(){
  if (!confirm('Discard edits made in this browser and return to the recorded verdicts?')) return;
  localStorage.removeItem(EVAL_STORE);
  const seed = JSON.parse(JSON.stringify(EVAL_SEED));
  Object.keys(EVAL_VERDICTS).forEach(k => delete EVAL_VERDICTS[k]);
  Object.keys(seed).forEach(k => { EVAL_VERDICTS[k] = seed[k]; });
  render();
}

// What actually happened - built from the run, never from the expectation.
function evalActual(appId){
  const r = RESULTS[appId];
  if (!r) return null;
  if (r.status === 'RUNNING') return { running: true };
  if (r.status === 'ERROR') return { error: r.error };
  const m = MERCHANTS.find(x => x.application_id === appId);
  const policy = simulateCase(m);
  const live = r.mode === 'live';
  const p = live ? parseAgentOutput(r.raw) : null;
  return {
    kind: policy.kind,
    signals: fraudSignals(m).length,
    mode: live ? 'live agent' : 'policy engine',
    outcome: live ? ((p.ok && p.fields.RECOMMENDATION) || 'output did not match format') : r.headline,
    gates: policy.glance.gatesPassed + ' of ' + policy.glance.gatesTotal,
    score: policy.glance.score,
    spend: policy.glance.spend,
    stop: (policy.fields.STOP_RULE || '').split(' ')[0],
    summary: theAsk(r, m),
    agreement: live ? ((p.ok && (p.fields.RECOMMENDATION || '').toUpperCase()
      .indexOf(policy.headline.split(' ')[0]) !== -1) ? 'agrees with the policy engine'
      : 'DISAGREES with the policy engine') : null
  };
}
// The eval cases that actually have an application behind them.
function evalCaseList(){
  return EVAL_CASES.filter(e => MERCHANTS.some(m => m.application_id === e.application_id));
}

// RESULTS lives in memory only, so a reload would erase the fact that the suite
// was ever run. The run record persists instead - that is what makes the
// scoreboard evidence rather than a session counter.
const EVAL_RUN_STORE = 'sentry_eval_lastrun';
function loadLastRun(){
  try { return JSON.parse(localStorage.getItem(EVAL_RUN_STORE)); }
  catch(e){ return null; }
}
function evalsRanNow(){
  return evalCaseList().filter(e => {
    const r = RESULTS[e.application_id];
    return r && r.status !== 'RUNNING';   // an errored run still ran
  }).length;
}
// Agreement between the live agent and the independent policy engine, over the
// eval cases actually run live this session. This is the number that separates
// a validated policy from a validated agent.
function liveAgreement(){
  let agree = 0, total = 0;
  for (const e of evalCaseList()){
    const r = RESULTS[e.application_id];
    if (!r || r.mode !== 'live' || r.status !== 'OK') continue;
    total++;
    const p = parseAgentOutput(r.raw);
    const m = MERCHANTS.find(x => x.application_id === e.application_id);
    const policy = simulateCase(m);
    if (p.ok && (p.fields.RECOMMENDATION || '').toUpperCase()
        .indexOf(policy.headline.split(' ')[0]) !== -1) agree++;
  }
  return { agree, total };
}
function recordEvalRun(){
  const la = liveAgreement();
  try { localStorage.setItem(EVAL_RUN_STORE,
    JSON.stringify({ at: new Date().toISOString(), count: evalsRanNow(),
                     liveAgree: la.agree, liveTotal: la.total })); }
  catch(e){ /* storage blocked - the strip falls back to this session's count */ }
}

async function runEval(appId){ await runCase(appId); recordEvalRun(); render(); }
async function runAllEvals(){
  for (const e of evalCaseList()) await runCase(e.application_id);
  recordEvalRun();
  render();
}

/* ---- COST & STOP DISCIPLINE - the cheapest-sufficient reasoning, measured.
   Every number is computed from the tool evidence, none is asserted. The
   engine is deterministic, so this covers the whole book without a run. ---- */
function costMetrics(){
  const per = [];
  for (const m of MERCHANTS){
    const tools = TOOL_EVIDENCE[m.application_id] || [];
    const spend = tools.reduce((a, t) => a + (Number(t.cost) || 0), 0);
    const mand = tools.filter(t => MANDATORY.indexOf(t.tool_name) !== -1)
      .reduce((a, t) => a + (Number(t.cost) || 0), 0);
    const exception = tools.some(t => t.vp_9_5_exception);
    // VP-9.2: no free public source may be consulted after the first paid call.
    const firstPaid = tools.findIndex(t => (Number(t.cost) || 0) > 0);
    const freeFirstOk = firstPaid === -1 || !tools.some((t, i) =>
      i > firstPaid && (Number(t.cost) || 0) === 0 &&
      (t.source_type === 'live_public_source' || t.source_type === 'public_web'));
    per.push({ id: m.application_id, spend,
      tier: exception ? 'EXCEPTION' : spend <= mand + 0.001 ? 'BASELINE' : 'EXTENDED',
      declined: tools.some(t => t.result_status === 'Not called'),
      suppressed: tools.some(t => t.eg_note), freeFirstOk });
  }
  const n = per.length, count = t => per.filter(x => x.tier === t).length;
  return { n, per,
    avg: per.reduce((a, x) => a + x.spend, 0) / n,
    baseline: count('BASELINE'), extended: count('EXTENDED'), exceptions: count('EXCEPTION'),
    declines: per.filter(x => x.declined).length,
    suppressed: per.filter(x => x.suppressed).length,
    freeViolations: per.filter(x => !x.freeFirstOk).length };
}
function efficiencyPanel(){
  const c = costMetrics();
  const pct = Math.round(100 * c.baseline / c.n);
  const t = (v, l, cls) => '<div class="stat ' + (cls || '') + '"><div class="n">' + v +
    '</div><div class="l">' + l + '</div></div>';
  let h = '<div class="h4" style="margin-top:var(--sp-4)">Cost &amp; stop discipline &mdash; all ' +
    c.n + ' applications</div>';
  h += '<p class="t-muted">The product exists to find the cheapest sufficient verification path. ' +
    'This strip measures that reasoning; every number is computed from the tool evidence.</p>';
  h += '<div class="scoreboard">' +
    t('$' + c.avg.toFixed(2), 'Avg cost / case', c.avg <= 3.50 ? 'ok' : 'danger') +
    t(pct + '<span class="muted">%</span>', 'Stopped at baseline', pct >= 70 ? 'ok' : 'danger') +
    t(c.exceptions, 'VP-9.5 exceptions', c.exceptions <= Math.ceil(c.n * 0.10) ? 'ok' : 'danger') +
    t(c.declines, 'Spends declined', '') +
    t((c.n - c.freeViolations) + '<span class="muted">/' + c.n + '</span>', 'Free sources first',
      c.freeViolations === 0 ? 'ok' : 'danger') +
    '</div>';
  h += '<div class="scrollx"><table class="tbl"><tr><th>Stop tier</th><th>Cases</th><th>Bar, and what a breach triggers</th></tr>' +
    '<tr><td class="t-2"><b>Mandatory baseline only</b></td><td>' + c.baseline +
      '</td><td class="t-2">At least 70% of cases. Below it, cheapest-sufficient is not working: the decision owner reviews cascade ordering and tool pricing before the pilot continues.</td></tr>' +
    '<tr><td class="t-2"><b>Extended, within the $5.00 ceiling</b></td><td>' + c.extended +
      '</td><td class="t-2">Paid follow-ups where the baseline left a question open. No bar of its own; it moves inversely with the baseline share.</td></tr>' +
    '<tr><td class="t-2"><b>VP-9.5 budget exception</b></td><td>' + c.exceptions +
      '</td><td class="t-2">At most 10% of cases, and every one must evidence all five conditions on screen. One exception without them is a hard stop.</td></tr>' +
    '</table></div>';
  h += '<p class="t-muted">Discipline counters: ' + c.declines + ' spend' + (c.declines === 1 ? '' : 's') +
    ' declined under VP-9.6 (the case referred regardless, so the money could not be decisive) &middot; ' +
    c.suppressed + ' case' + (c.suppressed === 1 ? '' : 's') + ' with optional paid investigation suppressed under EG-6 &middot; ' +
    'free-before-paid ordering (VP-9.2) machine-checked per case. Average cost above $3.50 for a week ' +
    'triggers the same review as a baseline-share breach.</p>';
  return h;
}

function evalScoreboard(){
  const cases = evalCaseList();
  const tally = { 'Pass': 0, 'Needs work': 0, 'Fail': 0 };
  cases.forEach(e => {
    const v = (EVAL_VERDICTS[e.case_id] || {}).verdict;
    if (tally[v] !== undefined) tally[v]++;
  });
  const lr  = loadLastRun();
  const ran = Math.max(evalsRanNow(), (lr && lr.count) || 0);
  const when = lr
    ? new Date(lr.at).toLocaleDateString(undefined, { day:'numeric', month:'short', year:'numeric' })
    : 'Not yet';
  // Zero is not coloured: a green 0 Fail and a green 9 Pass must not look alike.
  const t = (n, l, cls) => '<div class="stat ' + (cls || '') + '"><div class="n">' + n +
    '</div><div class="l">' + l + '</div></div>';
  return '<div class="scoreboard">' +
    t(tally['Pass'],        'Pass',       tally['Pass']        ? 'ok'     : '') +
    t(tally['Needs work'],  'Needs work', tally['Needs work']  ? 'warn'   : '') +
    t(tally['Fail'],        'Fail',       tally['Fail']        ? 'danger' : '') +
    t(ran + ' / ' + cases.length, 'Cases run') +
    t(when, 'Last run', 'date') +
    (function(){
      const la = liveAgreement();
      const a = la.total ? la : (lr && lr.liveTotal ? { agree: lr.liveAgree, total: lr.liveTotal } : null);
      if (!a || !a.total) return '';
      return t(a.agree + ' / ' + a.total, 'Live agreement', a.agree === a.total ? 'ok' : 'danger');
    })() +
    '</div>';
}
function verdictPicker(caseId){
  const cur = (EVAL_VERDICTS[caseId] || {}).verdict;
  const opt = (v, cls) => '<span class="chip verdict ' + (cur === v ? 'on ' + cls : '') +
    '" onclick="setVerdict(\'' + caseId + '\',\'' + v + '\')">' + v + '</span>';
  return '<div class="filters">' + opt('Pass','v-pass') + opt('Needs work','v-warn') + opt('Fail','v-fail') + '</div>';
}

/* ---- IMPROVEMENT CARD (prompt 19) - what one eval finding changed ----
   The story is deliberately about ONE change. The other three fixes are listed
   underneath as supporting work, not blended into the headline. */
const IMPROVEMENT = {
  driver: 'E-03 - Synthetic identity with valid business (raised again by E-05)',
  before:
    'Every case that did not fast-track was badged REFUSED, in red: "REFUSED - REFER TO UNDERWRITER" ' +
    'or "REFUSED - INSUFFICIENT EVIDENCE". Two things were wrong with that. Refusal described the ' +
    'APPLICATION, which reads as an adverse action the agent is not permitted to take - it may refuse ' +
    'to decide, never to decline (VP-12.1), and EG-3 states that ineligibility is routing, not a ' +
    'finding. And one red badge covered both a contradicted identity and a vendor outage, so an ' +
    'underwriter could not tell a fraud question from a paperwork one without opening the case.',
  change: [
    'Split the outcome vocabulary at the source. STATUS in the system prompt is now ESCALATE-FRAUD-REVIEW, ' +
      'ESCALATE-EVIDENCE-GAP or ESCALATE-EXPOSURE-ROUTING, and the prompt states that what is refused is ' +
      'fast-track handling, never the application.',
    'Reserved red for contradicted evidence. A contradiction badges NEEDS REVIEW - POTENTIAL FRAUD in red; ' +
      'a gap badges REFER TO UNDERWRITER or INSUFFICIENT EVIDENCE in amber.',
    'Made the escalation kind derive from the status rather than be recomputed, after a first attempt let ' +
      'E-05 - a vendor outage - badge itself as fraud. One source of truth.',
    'Added outcomeWord(), so the queue and the badge cannot drift apart. They did, briefly.'
  ],
  after:
    'E-03, E-04, E-06 and E-08 badge red as NEEDS REVIEW - POTENTIAL FRAUD. E-05, a vendor outage, badges ' +
    'amber as INSUFFICIENT EVIDENCE. E-09 badges amber as MANUAL UNDERWRITING, a routing call. The engine ' +
    'decided identically before and after - 11 fast-track, 7 referred, 1 manual, 0 errors, and APP-1018 ' +
    'still scores 100 and still refuses. What changed is what the underwriter is told.',
  also: [
    ['E-07', 'The VP-9.5 budget exception now shows its rationale and all five conditions on screen, with a ' +
             'gates-passed / contradicted / not-established line, instead of sitting in the evidence drawer.'],
    ['E-06, E-08, E-09', 'Fraud checks are reported on every case, ranked worst-first, including the clean ones. ' +
             'E-09 shows its 11 completed controls; E-06 gets a composite shell-company pattern that outranks its parts.'],
    ['E-02, E-05', 'Every open item names the document that closes it and who can close it. Thin-file fast-tracks ' +
             'get elevated monitoring rather than paperwork a new business could not produce (VP-6.1, VP-6.3).']
  ]
};
function improvementCard(){
  const I = IMPROVEMENT;
  let h = '<div class="h4" style="margin-top:var(--sp-5)">Improvement on the record</div>';
  h += '<div class="dcard"><p class="t-muted">Driven by <b>' + esc(I.driver) + '</b></p>';
  h += '<p>' + badge('BEFORE','danger') + '</p><p class="t-2">' + esc(I.before) + '</p>';
  h += '<p>' + badge('CHANGE','warn') + '</p><ul>';
  for (const c of I.change) h += '<li class="t-2">' + esc(c) + '</li>';
  h += '</ul>';
  h += '<p>' + badge('AFTER','ok') + '</p><p class="t-2">' + esc(I.after) + '</p>';
  h += '<details><summary><b>Also changed in the same pass</b> <span class="t-muted">the other five notes</span></summary><ul>';
  for (const a of I.also) h += '<li class="t-2"><b class="mono">' + esc(a[0]) + '</b> &mdash; ' + esc(a[1]) + '</li>';
  h += '</ul></details></div>';
  return h;
}


/* ---- KNOWN LIMITATIONS (prompt 20) ----
   Written as scope decisions. Anything here that reads like an apology is wrong;
   anything that reads like marketing is worse. Each one is checkable in the code. */
const LIMITATIONS = [
  ['One loop, one market, one language',
   'This verifies the person, the business, and the link between them for a US merchant ' +
   'application, and stops. It does not board, price, set reserves, monitor after boarding, ' +
   'or re-verify on change. It reads and writes English only, and every policy citation ' +
   'assumes US entity registries and US identity documents.'],
  ['Synthetic world, recorded vendors',
   '19 synthetic applications and 325 recorded tool responses. Three sources are genuinely ' +
   'live and free (GLEIF, RDAP, FDIC); SEC EDGAR is permitted by policy but never called. ' +
   'There is no bureau, no identity vendor, no core banking connection, and no write-back ' +
   'to any system. The ordered event stream covers only APP-1001 to APP-1006, so the other ' +
   '13 applications show no application events. New data must match the exact column and ' +
   'field shape in data/ or it will not load.'],
  ['One case at a time, and results do not survive a reload',
   'Run All processes cases in sequence, not in parallel, and there is no queue, no ' +
   'assignment, and no concurrency. Run results live in memory: reload and the runs are ' +
   'gone. Only the eval verdicts, the last-run date, your run-mode choice, your skin and ' +
   'your API key persist, and all of it lives in this one browser - nothing is shared ' +
   'between people, and clearing site data clears the lot.'],
  ['The policy engine proves the policy, not the agent',
   'The default mode is a deterministic re-implementation of verification_policy_v1.md ' +
   'running in the page. It is not the model. It shows that the policy decides the same ' +
   'way every time, which is exactly what a model cannot promise. Only a live run shows ' +
   'whether the agent follows that policy, and the agreement check between the two exists ' +
   'only for cases actually run in live mode.'],
  ['A prototype of a control, not a control',
   'The scores, weights and thresholds were invented for this build and have never been ' +
   'validated against real outcomes. The FCRA and ECOA handling (VP-15) is illustrative: ' +
   'it shows where adverse-action duties and disparate-impact testing would attach, and ' +
   'implements none of them. There is no model governance, no fair-lending testing, no ' +
   'retention, and no access control. It is styled in the spirit of the U.S. Bank brand ' +
   'and is not built on any internal design system.']
];
function limitationsPanel(){
  let h = '<div class="h4" style="margin-top:var(--sp-5)">Known limitations</div>';
  h += '<p class="t-muted">Scope decisions, not confessions. Each one is a starting point ' +
       'for the pilot plan rather than something to fix before a demo.</p><ol class="openlist">';
  for (const l of LIMITATIONS)
    h += '<li><b>' + esc(l[0]) + '</b><div class="t-2">' + esc(l[1]) + '</div></li>';
  return h + '</ol>';
}

function evalsPanel(){
  const cases = evalCaseList();
  const done = cases.filter(e => RESULTS[e.application_id]).length;
  const judged = cases.filter(e => (EVAL_VERDICTS[e.case_id] || {}).verdict).length;
  let h = '<div class="panel"><div class="panel-head">Evaluation &mdash; ' + cases.length +
          ' cases</div><div class="panel-body">';
  h += evalScoreboard();
  h += efficiencyPanel();
  h += '<p><button class="btn primary" onclick="runAllEvals()">Run all ' + cases.length +
       ' eval cases</button> ' +
       (judged ? '<button class="btn" onclick="clearVerdicts()">Reset verdicts</button> ' : '') +
       '<span class="t-muted">' + done + ' run &middot; ' + judged +
       ' judged &middot; ' + (getMode()==='sim' ? 'policy engine' : 'live agent') + '</span></p>';
  h += '<p class="t-muted">Expected behaviour is read verbatim from <span class="mono">data/eval_cases.csv</span>. ' +
       'Actual is built from the run. You judge the verdict &mdash; the agent does not grade itself. ' +
       'Verdicts and notes save to this browser as you type and survive reload; ' +
       'the recorded set lives in <span class="mono">data/eval_verdicts.csv</span>.</p>';
  h += '<div class="scrollx"><table class="evals-table"><tr>' +
       '<th style="width:15%">Case</th><th style="width:34%">Expected behaviour</th>' +
       '<th style="width:33%">Actual</th><th style="width:18%">Verdict</th></tr>';
  for (const e of cases){
    const a = evalActual(e.application_id);
    h += '<tr><td><b>' + esc(e.case_id) + '</b><div class="t-2">' + esc(e.case_name) + '</div>' +
      '<div class="t-muted mono">' + esc(e.application_id) + '</div>' +
      '<div style="margin-top:var(--sp-2)"><button class="btn" onclick="runEval(\'' + e.application_id +
      '\')">' + (a ? 'Re-run' : 'Run') + '</button></div></td>';
    h += '<td class="t-2">' + esc(e.expected_behavior) + '</td><td>';
    if (!a) h += '<span class="t-muted">Not run yet.</span>';
    else if (a.running) h += '<span class="thinking">Running&hellip;</span>';
    else if (a.error) h += '<span class="t-danger">Run error: ' + esc(a.error) + '</span>';
    else {
      h += '<div>' + verdictBadge(a.outcome, a.kind) + '</div>';
      h += '<div class="t-2" style="margin-top:var(--sp-2)">' + esc(a.summary) + '</div>' +
        '<div class="t-muted" style="margin-top:var(--sp-2)">gates ' + esc(a.gates) + ' &middot; score ' +
        a.score + ' &middot; spend $' + a.spend.toFixed(2) + ' &middot; stop ' + esc(a.stop) +
        ' &middot; ' + (a.signals ? a.signals + ' fraud signal' + (a.signals>1?'s':'') : 'no fraud signal') +
        ' &middot; ' + esc(a.mode) + '</div>';
      if (a.agreement) h += '<div class="' + (a.agreement.indexOf('DIS') === 0 ? 't-danger' : 't-ok') +
        '">' + esc(a.agreement) + '</div>';
    }
    h += '</td><td>' + verdictPicker(e.case_id) +
      '<textarea rows="3" placeholder="Your note - specific enough to act on" oninput="setEvalNote(\'' +
      e.case_id + '\', this.value)">' + esc((EVAL_VERDICTS[e.case_id] || {}).note || '') + '</textarea></td></tr>';
  }
  h += '</table></div>';
  h += improvementCard();
  h += limitationsPanel();
  return h + '</div></div>';
}

function mainPanel(){
  if (!SELECTED)
    return '<div class="panel"><div class="panel-body"><div class="empty">' +
      '<div class="headline">Verify the person, the business, and the link between them &mdash; ' +
      'then recommend or refer, with a person always deciding.</div>' +
      '<p>Sentry runs every required check, stops at the cheapest sufficient point, and hands you either ' +
      'a fast-track recommendation or a referral with the evidence already assembled. ' +
      'It never approves, pends or denies on its own.</p>' +
      '<p class="t-2"><b>Pick a case to start.</b></p>' +
      '<p class="filters demo">' + demoCases().map(x =>
        '<span class="chip demochip" title="' + esc(x.tests) + '" onclick="loadDemo(\'' + x.appId + '\')">' +
        esc(x.label) + '</span>').join('') + '</p>' +
      '<p class="t-muted">' + MERCHANTS.length + ' synthetic applications. No real people or bank records.</p>' +
      '</div></div></div>';

  const m = MERCHANTS.find(x => x.application_id === SELECTED);
  const r = RESULTS[SELECTED];
  const ran = r && r.status !== 'RUNNING' && r.status !== 'ERROR' &&
              !(r.mode === 'live' && !parseAgentOutput(r.raw).ok);
  const ec = evalCaseFor(SELECTED);

  let h = '<div class="panel"><div class="panel-head">' + esc(m.application_id) + ' &middot; ' +
          esc(m.business_legal_name) + (ec ? ' <span class="t-muted">' + esc(ec.case_id) + '</span>' : '') +
          '</div><div class="panel-body">';

  // ---- not run yet: one button, nothing else ----
  if (RUNSTATE && RUNSTATE.id === SELECTED) return h + thinkingHTML() + '</div></div>';
  if (!r){
    h += applicantSummary(m);
    const liveNoKey = getMode() === 'live' && !getKey();
    h += '<p><button class="btn primary big" onclick="runCase(\'' + SELECTED + '\')">Run verification</button> ' +
         '<span class="t-muted">' + (getMode()==='sim' ? 'policy engine &middot; free'
           : 'live agent &middot; ' + esc(MODEL)) + '</span></p>';
    if (liveNoKey)
      h += '<div class="error-note">Live agent mode is on but no API key is saved. Add one in Settings, or ' +
           '<button class="btn" onclick="setMode(\'sim\')">use the policy engine</button>.</div>';
    return h + '</div></div>';
  }
  if (r.status === 'RUNNING') return h + thinkingHTML() + '</div></div>';
  if (r.status === 'ERROR') return h + errorState(r, SELECTED) + '</div></div>';
  if (r.mode === 'live' && !parseAgentOutput(r.raw).ok)
    return h + '<div class="error-note"><b>Agent output did not match format.</b> Raw reply below.</div>' +
      '<div class="well">' + esc(r.raw) + '</div>' +
      '<p><button class="btn" onclick="runCase(\'' + SELECTED + '\')">Run again</button></p></div></div>';

  // ---- THE DECISION FIRST ----
  h += decisionCard(SELECTED);

  const why = r.mode === 'live' ? (parseAgentOutput(r.raw).fields.WHY || '') : r.fields.WHY;

  // ---- the business at a glance, then one scannable table (underwriter feedback) ----
  h += bizTiles(m, r);
  h += verificationTable(m, r);
  h += actionsStrip(r, m);
  h += costPanel(m);
  h += stepUpPanel(SELECTED);

  if (r.mode === 'live'){
    const policy = simulateCase(m);
    const agrees = (parseAgentOutput(r.raw).fields.RECOMMENDATION||'').toUpperCase()
                     .indexOf(policy.headline.split(' ')[0]) !== -1;
    if (!agrees) h += '<div class="error-note"><b>The agent and the policy engine disagree.</b> ' +
      'Do not accept without review.</div>';
  }

  // ---- the applicant, on demand ----
  h += '<details><summary><b>Application details</b></summary>' + applicantSummary(m) + '</details>';

  // ---- everything else, one click ----
  h += evidenceHTML(SELECTED);

  // ---- the loop view, for walking someone through it ----
  if (VIEW === 'loop'){
    h += '<div class="sub">' +
      stage(1, 'Input', 'The application as submitted.') + applicantSummary(m) +
      stage(2, 'Context', 'What the agent may read. Nothing else.') + contextHTML(SELECTED) +
      stage(3, 'Decision', 'What it chose and why.') +
        '<p>' + verdictBadge(r.headline, r.kind) + '</p><p class="t-2">' + esc(why) + '</p>' +
      stage(4, 'Output', 'Labelled fields a person can judge.') +
        fieldRows(r.mode === 'live' ? parseAgentOutput(r.raw).fields : r.fields, r.mode === 'live') +
      stage(5, 'Review', 'A person decides. Always.') +
        '<p class="t-2">Approve, pend for documents, or deny. Recorded in the run log.</p>' +
      '</div>';
  }
  h += '<p><button class="btn" onclick="runCase(\'' + SELECTED + '\')">Re-run verification</button></p>';
  return h + '</div></div>';
}

// Plain-English why, built from the evidence rather than the gate names.
function plainWhy(r){
  const bl = r.blockers || [], v = r.verified || [];
  if (r.headline === 'MANUAL UNDERWRITING REQUIRED')
    return 'Exposure is too high for a systematic decision, so this goes to manual underwriting. ' +
           'Nothing about the applicant is in question - all ' + v.length + ' identity and business checks came back clean.';
  if (!bl.length)
    return 'All ' + v.length + ' required checks returned a clean result: identity, business registration, ' +
           'the applicant\'s authority to act, sanctions, negative history and settlement-account ownership.';
  const lead = v.length + ' of ' + r.glance.gatesTotal + ' checks came back clean. ';
  const sents = [];
  for (const b of bl)
    for (const sn of String(b.human || '').split(/(?<=\.)\s+/))
      if (sn.trim() && sents.indexOf(sn.trim()) === -1) sents.push(sn.trim());
  const tail = bl.length > 2 ? ' Plus ' + (bl.length - 2) + ' related item(s) below.' : '';
  return lead + sents.slice(0, 2).join(' ') + tail;
}
function applicantSummary(m){
  const eg = egStatus(m);
  const row = (k, v) => '<div class="field"><div class="k">' + k + '</div><div class="v">' + v + '</div></div>';
  return row('Applicant', esc(m.applicant_full_name) + ' <span class="t-muted">claims ' +
             esc(m.applicant_claimed_role) + '</span>') +
    row('Business', esc(m.entity_type) + ', ' + esc(m.jurisdiction) + ', formed ' + esc(m.formation_date)) +
    row('Activity', esc(m.mcc) + ' ' + esc(m.mcc_description) +
        (m.high_risk_industry==='yes' ? ' ' + badge('HIGH RISK','warn') : '')) +
    row('Volume', money(m.annual_payment_volume_usd) + '/yr, avg ticket ' + money(m.average_ticket_usd) +
        ', delivery ' + esc(m.delayed_delivery_days) + 'd' +
        (!eg.eligible ? ' ' + badge('MANUAL ROUTE','warn') : '')) +
    row('Settlement', 'account &middot;' + esc(m.bank_account_last4) + ', held by ' + esc(m.bank_account_holder_name)) +
    (m.existing_usbank_deposit_relationship==='yes'
      ? row('Bank relationship', badge('EXISTING &mdash; PROVENANCE CHECKED','warn')) : '');
}
function topbar(){
  const k = getKey();
  return '<div class="topbar">' +
    '<span class="product">U.S. Bank <span style="opacity:.72;font-weight:400">|</span> Sentry</span>' +
    '<span class="t-muted">Merchant Identity &amp; Business Verification</span>' +
    '<span class="protochip">PROTOTYPE &middot; SYNTHETIC DATA</span>' +
    '<span class="meta">' + MERCHANTS.length + ' cases &middot; ' +
      (getMode()==='sim' ? 'policy engine' : 'live &middot; ' + esc(MODEL)) +
      ' &middot; policy v1.1</span>' +
    '<span class="viewtog">' +
      '<span class="chip' + (VIEW==='work'?' on':'') + '" onclick="setView(\'work\')">Review</span>' +
      '<span class="chip' + (VIEW==='evals'?' on':'') + '" onclick="setView(\'evals\')">Evals</span>' +
      '<span class="chip' + (VIEW==='loop'?' on':'') + '" onclick="setView(\'loop\')">Show the loop</span>' +
    '</span>' + skinSwitcherSlot() + '</div>';
}

function render(){
  applySkin();
  if (VIEW === 'evals'){
    document.getElementById('root').innerHTML = topbar() +
      '<div class="console evalsview"><div class="col">' + evalsPanel() + '</div></div>';
    return;
  }
  document.getElementById('root').innerHTML = topbar() +
    '<div class="console">' +
      '<div class="col col-cases">' + casesPanel() + '</div>' +
      '<div class="col col-main">' + mainPanel() + '</div>' +
      '<div class="col col-log">' + logPanel() + settingsHTML() + '</div>' +
    '</div>';
}
document.addEventListener('DOMContentLoaded', render);
"""

html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sentry - Merchant Verification Agent</title>
<style>
/* ═══════════════════════════════════════════════════════════════════
   AGENTIC AI CAPSTONE — LOCKED DESIGN TOKENS  v0.3
   The look ships in the box. Nobody chooses a font.

   RULES (for the AI building the prototype):
   - Inline this file into index.html. Use ONLY these tokens.
   - No new colors. No new fonts. No emoji as icons.
   - Skins switch by setting data-skin="ops" | "studio" | "term" on <html>.
   - Never render body text below 13px (--fs-0).
   ═══════════════════════════════════════════════════════════════════ */

:root {
  /* type */
  --font-ui: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-mono: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace;
  --fs-0: 13px;  /* meta, log lines — absolute floor */
  --fs-1: 14px;  /* body */
  --fs-2: 16px;  /* emphasized body, buttons */
  --fs-3: 20px;  /* panel titles */
  --fs-4: 28px;  /* page title, stat numbers */
  --lh: 1.5;

  /* spacing & shape */
  --sp-1: 4px; --sp-2: 8px; --sp-3: 12px; --sp-4: 16px; --sp-5: 24px; --sp-6: 32px;
  --radius: 10px;
  --radius-sm: 6px;
  --border-w: 1px;

  /* status colors — shared across all skins */
  --ok: #1FA971;        /* pass / approved */
  --warn: #D98E04;      /* needs work / pending */
  --danger: #D64545;    /* fail / escalate / refused */
  --info: #3B82F6;      /* running / info */
}

/* ── SKIN: OPERATIONS (dark) — default ─────────────────────────── */
:root, [data-skin="ops"] {
  --bg: #0F1420;         /* page */
  --bg-raise: #171E2E;   /* panels, cards */
  --bg-inset: #0B0F18;   /* wells, log */
  --line: #263049;       /* borders */
  --ink: #E8EDF7;        /* headings, primary text */
  --ink-2: #9AA6BF;      /* secondary text */
  --ink-3: #5E6A85;      /* meta */
  --accent: #6C8CFF;     /* brand accent: buttons, active states */
  --accent-ink: #FFFFFF; /* text on accent */
  --chip: #1E2740;       /* tags, chips */
  --shadow: 0 1px 2px rgba(0,0,0,.4), 0 12px 32px -12px rgba(0,0,0,.55);
  --font-body: var(--font-ui);
}

/* ── SKIN: STUDIO (light) ──────────────────────────────────────── */
[data-skin="studio"] {
  --bg: #F6F7FB;
  --bg-raise: #FFFFFF;
  --bg-inset: #EEF0F6;
  --line: #E1E5EF;
  --ink: #131A2A;
  --ink-2: #4C5670;
  --ink-3: #8B93A9;
  --accent: #4056C9;
  --accent-ink: #FFFFFF;
  --chip: #EDF0FA;
  --shadow: 0 1px 2px rgba(19,26,42,.06), 0 12px 28px -14px rgba(19,26,42,.18);
  --font-body: var(--font-ui);
}

/* ── SKIN: TERMINAL (mono) ─────────────────────────────────────── */
[data-skin="term"] {
  --bg: #0C0F0C;
  --bg-raise: #121712;
  --bg-inset: #080B08;
  --line: #223122;
  --ink: #D7F5DC;
  --ink-2: #8FBE97;
  --ink-3: #567A5D;
  --accent: #35D07F;
  --accent-ink: #06130A;
  --chip: #16301E;
  --shadow: 0 0 0 1px rgba(53,208,127,.08), 0 12px 32px -14px rgba(0,0,0,.7);
  --font-body: var(--font-mono);
}

/* ═══ BASE ═══ */
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font-family: var(--font-body); font-size: var(--fs-1); line-height: var(--lh);
}

/* ═══ LAYOUT ═══ */
.topbar {
  display: flex; align-items: center; gap: var(--sp-3);
  padding: var(--sp-3) var(--sp-5);
  background: var(--bg-raise); border-bottom: var(--border-w) solid var(--line);
}
.topbar .product { font-size: var(--fs-2); font-weight: 700; letter-spacing: .01em; }
.topbar .meta { color: var(--ink-3); font-size: var(--fs-0); margin-left: auto; }

.console {
  display: grid; grid-template-columns: 300px 1fr 320px;
  gap: var(--sp-4); padding: var(--sp-4); align-items: start;
  min-height: calc(100vh - 58px);
}
@media (max-width: 1100px) { .console { grid-template-columns: 1fr; } }

.panel {
  background: var(--bg-raise); border: var(--border-w) solid var(--line);
  border-radius: var(--radius); box-shadow: var(--shadow);
}
.panel-head {
  padding: var(--sp-3) var(--sp-4); border-bottom: var(--border-w) solid var(--line);
  font-size: var(--fs-0); font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
  color: var(--ink-2);
}
.panel-body { padding: var(--sp-4); }

/* ═══ STAGE LABELS — the loop, named on screen ═══ */
.stage {
  display: inline-flex; align-items: center; gap: var(--sp-2);
  font-size: var(--fs-0); font-weight: 700; letter-spacing: .14em; text-transform: uppercase;
  color: var(--accent); margin: var(--sp-4) 0 var(--sp-2);
}
.stage::before {
  content: attr(data-n); display: inline-flex; align-items: center; justify-content: center;
  width: 22px; height: 22px; border-radius: 50%;
  background: var(--accent); color: var(--accent-ink);
  font-size: var(--fs-0); letter-spacing: 0;   /* 13px is the kit floor; the circle grew to fit */
}

/* ═══ CARDS (case list) ═══ */
.case-card {
  padding: var(--sp-3) var(--sp-4); border: var(--border-w) solid var(--line);
  border-radius: var(--radius-sm); background: var(--bg-raise);
  cursor: pointer; margin-bottom: var(--sp-2);
}
.case-card:hover { border-color: var(--accent); }
.case-card.active { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent) inset; }
.case-card .id { font-family: var(--font-mono); font-size: var(--fs-0); color: var(--ink-3); }
.case-card .title { font-weight: 600; }

/* ═══ CHIPS (one-click demo cases, citations) ═══ */
.chip {
  display: inline-flex; align-items: center; gap: var(--sp-1);
  padding: 4px 12px; border-radius: 999px;
  background: var(--chip); color: var(--ink-2);
  border: var(--border-w) solid var(--line);
  font-size: var(--fs-0); font-weight: 600; cursor: pointer;
}
.chip:hover { color: var(--ink); border-color: var(--accent); }
.chip.cite { cursor: default; font-family: var(--font-mono); }

/* ═══ OUTPUT FIELDS — labeled, judgeable in under a minute ═══ */
.field { display: grid; grid-template-columns: 160px 1fr; gap: var(--sp-3); padding: var(--sp-2) 0; border-bottom: var(--border-w) solid var(--line); }
.field:last-child { border-bottom: 0; }
.field .k { font-size: var(--fs-0); font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--ink-3); padding-top: 2px; }
.field .v { color: var(--ink); }
.field .v.why { color: var(--ink-2); font-style: italic; }

/* ═══ STATUS BADGES ═══ */
.badge {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 3px 10px; border-radius: 999px;
  font-size: var(--fs-0); font-weight: 700; letter-spacing: .04em;
}
.badge::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.badge.ok      { color: var(--ok);     background: color-mix(in srgb, var(--ok) 14%, transparent); }
.badge.warn    { color: var(--warn);   background: color-mix(in srgb, var(--warn) 14%, transparent); }
.badge.danger  { color: var(--danger); background: color-mix(in srgb, var(--danger) 14%, transparent); }
.badge.info    { color: var(--info);   background: color-mix(in srgb, var(--info) 14%, transparent); }
.badge.neutral { color: var(--ink-2);  background: var(--chip); }

/* ═══ BUTTONS — the human gate ═══ */
.btn {
  display: inline-flex; align-items: center; gap: var(--sp-2);
  padding: 8px 18px; border-radius: var(--radius-sm);
  border: var(--border-w) solid var(--line);
  background: var(--bg-raise); color: var(--ink);
  font-family: var(--font-body); font-size: var(--fs-1); font-weight: 700;
  cursor: pointer;
}
.btn:hover { border-color: var(--accent); }
.btn:disabled { opacity: .45; cursor: not-allowed; }
.btn.primary { background: var(--accent); border-color: var(--accent); color: var(--accent-ink); }
.btn.approve { background: var(--ok); border-color: var(--ok); color: #fff; }
.btn.danger  { background: transparent; border-color: var(--danger); color: var(--danger); }
.btn.danger:hover { background: var(--danger); color: #fff; }

/* ═══ THE BOUNDARY LINE — quiet, permanent ═══ */
.boundary-note {
  font-size: var(--fs-0); color: var(--ink-3);
  border-left: 2px solid var(--accent); padding-left: var(--sp-3);
  margin-top: var(--sp-3);
}

/* ═══ RUN LOG ═══ */
.log {
  background: var(--bg-inset); border: var(--border-w) solid var(--line);
  border-radius: var(--radius-sm); padding: var(--sp-3);
  font-family: var(--font-mono); font-size: var(--fs-0);
  max-height: 420px; overflow: auto;
}
.log .row { display: flex; gap: var(--sp-3); padding: 3px 0; color: var(--ink-2); }
.log .row .t { color: var(--ink-3); flex: none; }
.log .row .action-approve  { color: var(--ok); }
.log .row .action-edit     { color: var(--warn); }
.log .row .action-escalate { color: var(--danger); }

/* ═══ EVALS ═══ */
.evals-table { width: 100%; border-collapse: collapse; font-size: var(--fs-1); }
.evals-table th {
  text-align: left; font-size: var(--fs-0); letter-spacing: .1em; text-transform: uppercase;
  color: var(--ink-3); padding: var(--sp-2) var(--sp-3); border-bottom: var(--border-w) solid var(--line);
}
.evals-table td { padding: var(--sp-3); border-bottom: var(--border-w) solid var(--line); vertical-align: top; }

.scoreboard { display: flex; gap: var(--sp-4); margin-bottom: var(--sp-4); }
.stat {
  flex: 1; padding: var(--sp-4); text-align: center;
  background: var(--bg-raise); border: var(--border-w) solid var(--line); border-radius: var(--radius);
}
.stat .n { font-size: var(--fs-4); font-weight: 800; line-height: 1.1; }
.stat .l { font-size: var(--fs-0); letter-spacing: .1em; text-transform: uppercase; color: var(--ink-3); }
.stat.ok .n { color: var(--ok); } .stat.warn .n { color: var(--warn); } .stat.danger .n { color: var(--danger); }
/* a date will not fit at --fs-4; step it down one kit size, no new type */
.stat.date .n { font-size: var(--fs-2); line-height: 1.35; }
.stat.txt .n  { font-size: var(--fs-2); line-height: 1.35; }
.vtable td { vertical-align: top; }
.asklist { margin: 0 0 var(--sp-3) var(--sp-4); padding-left: var(--sp-4); }
.vtable th:nth-child(1) { width: 21%; } .vtable th:nth-child(2) { width: 23%; }
.vtable th:nth-child(3) { width: 13%; } .vtable th:nth-child(4) { width: 43%; }
.vtable td.mono { font-size: var(--fs-0); word-break: break-word; }

/* ═══ STATES ═══ */
.thinking { display: inline-flex; align-items: center; gap: var(--sp-2); color: var(--info); font-weight: 600; }
.thinking::before { content: ""; width: 12px; height: 12px; border: 2px solid var(--info); border-top-color: transparent; border-radius: 50%; animation: spin .8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.empty {
  padding: var(--sp-6); text-align: center; color: var(--ink-2);
}
.empty .headline { font-size: var(--fs-3); font-weight: 700; color: var(--ink); margin-bottom: var(--sp-2); }

.error-note {
  padding: var(--sp-3) var(--sp-4); border-radius: var(--radius-sm);
  border: var(--border-w) solid var(--danger);
  background: color-mix(in srgb, var(--danger) 8%, transparent);
  color: var(--danger); font-size: var(--fs-1);
}

/* ── helpers: token references only. No new colours, no new fonts. ── */
.t-ok{color:var(--ok)} .t-danger{color:var(--danger)} .t-warn{color:var(--warn)}
.t-muted{color:var(--ink-2)} .t-2{color:var(--ink-2)} .t-meta{color:var(--ink-3)}
.mono{font-family:var(--font-mono)}
.tbl{width:100%;border-collapse:collapse;font-size:var(--fs-0)}
.tbl th{text-align:left;color:var(--ink-3);font-size:var(--fs-0);text-transform:uppercase;
  letter-spacing:.08em;padding:var(--sp-2) var(--sp-3) var(--sp-2) 0;
  border-bottom:var(--border-w) solid var(--line)}
.tbl td{padding:var(--sp-2) var(--sp-3) var(--sp-2) 0;
  border-bottom:var(--border-w) solid var(--line);vertical-align:top}
.well{background:var(--bg-inset);border:var(--border-w) solid var(--line);
  border-radius:var(--radius-sm);padding:var(--sp-3);font-family:var(--font-mono);
  font-size:var(--fs-0);white-space:pre-wrap;overflow-x:auto;margin:var(--sp-2) 0}
.sub{border:var(--border-w) solid var(--line);border-radius:var(--radius-sm);
  padding:var(--sp-3) var(--sp-4);margin:var(--sp-4) 0}
.h4{font-size:var(--fs-0);text-transform:uppercase;letter-spacing:.1em;color:var(--ink-3);
  font-weight:700;margin:var(--sp-4) 0 var(--sp-2)}
.vgrid{list-style:none;padding:0;margin:var(--sp-2) 0 0;column-count:2;column-gap:var(--sp-5)}
.vgrid li{margin-bottom:var(--sp-1);font-size:var(--fs-0);break-inside:avoid}
ol.blockers{padding-left:var(--sp-5);margin:var(--sp-2) 0}
ol.blockers li{margin-bottom:var(--sp-3)}
.closeline{font-size:var(--fs-0);margin-top:var(--sp-1);padding-left:var(--sp-2);
  border-left:2px solid var(--accent)}
textarea{width:100%;font-family:var(--font-mono);font-size:var(--fs-0);padding:var(--sp-3);
  background:var(--bg-inset);color:var(--ink);border:var(--border-w) solid var(--line);
  border-radius:var(--radius-sm)}
input[type=password]{width:100%;padding:var(--sp-2) var(--sp-3);font-family:var(--font-mono);
  font-size:var(--fs-0);background:var(--bg-inset);color:var(--ink);
  border:var(--border-w) solid var(--line);border-radius:var(--radius-sm)}
.bar{height:6px;border:var(--border-w) solid var(--line);border-radius:999px;
  overflow:hidden;margin:var(--sp-2) 0}
.barfill{height:100%;background:var(--accent)}
details>summary{cursor:pointer;color:var(--ink-2);font-size:var(--fs-0)}
h1,h2,h3{margin:0} p{margin:var(--sp-2) 0}
.case-card .badge{margin-top:var(--sp-1)}

/* ── app shell. Layout only: every value comes from a token. ── */
html,body{height:100%;overflow:hidden}
#root{display:flex;flex-direction:column;height:100vh}
.topbar{flex:none;flex-wrap:wrap}
.console{flex:1 1 auto;min-height:0;overflow:hidden;align-items:stretch;
  grid-template-columns:300px minmax(0,1fr) 340px}
.col{min-width:0;min-height:0;height:100%;overflow-y:auto;overflow-x:hidden;
  padding-right:var(--sp-1);scrollbar-width:thin}
.col>.panel{margin-bottom:var(--sp-4)}
.col>.panel:last-child{margin-bottom:0}
.panel{overflow:hidden}
.scrollx{overflow-x:auto;max-width:100%}
.field{grid-template-columns:160px minmax(0,1fr)}
.field .v,.field .k{min-width:0;overflow-wrap:anywhere}
.well,.log{overflow-wrap:anywhere}
.chip.cite{max-width:100%;overflow-wrap:anywhere}
ol.blockers,ul{overflow-wrap:anywhere}
.log{max-height:none}

/* two columns: the log drops under the work area */
@media (max-width:1199px){
  .console{grid-template-columns:260px minmax(0,1fr)}
  .col-log{grid-column:1 / -1;height:auto;overflow:visible}
}
/* one column: hand scrolling back to the page */
@media (max-width:860px){
  html,body{overflow:auto}
  #root{height:auto}
  .console{grid-template-columns:minmax(0,1fr);height:auto;overflow:visible}
  .col{height:auto;overflow:visible}
  .col-cases .panel-body{max-height:320px;overflow-y:auto}
  .field{grid-template-columns:minmax(0,1fr);gap:var(--sp-1)}
  .vgrid{column-count:1}
  .scoreboard{flex-wrap:wrap}
  .stat{flex:1 1 44%}
}
@media (max-width:520px){ .stat{flex:1 1 100%} }

/* the decision card - the only thing that must be seen */
.dcard{border:var(--border-w) solid var(--line);border-left:4px solid var(--accent);
  border-radius:var(--radius);background:var(--bg-inset);padding:var(--sp-4);margin:0 0 var(--sp-4)}
.dverdict{margin-bottom:var(--sp-2)}
.dask{font-size:var(--fs-2);line-height:1.45;margin:0 0 var(--sp-4);color:var(--ink)}
.dwhy{color:var(--ink-2);margin:0 0 var(--sp-4)}
.dactions{display:flex;flex-wrap:wrap;gap:var(--sp-2);margin-bottom:var(--sp-2)}
.dactions .btn{font-size:var(--fs-2);padding:10px 22px}
.btn.big{font-size:var(--fs-2);padding:10px 22px}
ul.openlist{list-style:none;padding:0;margin:var(--sp-2) 0}
ul.openlist li{padding:var(--sp-2) 0 var(--sp-2) var(--sp-3);
  border-left:2px solid var(--warn);margin-bottom:var(--sp-2)}
.viewtog{display:flex;gap:var(--sp-1);margin-left:var(--sp-3)}
.viewtog .chip{font-size:var(--fs-0);padding:2px 10px}
.qlink{cursor:pointer;color:var(--accent);font-weight:600}
/* compact: the demo strip must not crowd the queue it sits above */
.demobox{border:var(--border-w) solid var(--line);border-radius:var(--radius-sm);
  padding:var(--sp-2);margin-bottom:var(--sp-3);background:var(--bg-inset)}
.demobox>summary{font-weight:700;font-size:var(--fs-0);letter-spacing:.06em;text-transform:uppercase}
.filters.demo{margin:var(--sp-2) 0 0;gap:3px}
.chip.demochip{font-weight:600;padding:2px 8px;line-height:1.35}
.console.evalsview{grid-template-columns:minmax(0,1fr)}
.evals-table td{vertical-align:top}
.evals-table textarea{margin-top:var(--sp-2);font-family:var(--font-body);font-size:var(--fs-0)}
.chip.verdict{cursor:pointer}
.chip.verdict.on.v-pass{background:var(--ok);border-color:var(--ok);color:#fff}
.chip.verdict.on.v-warn{background:var(--warn);border-color:var(--warn);color:#fff}
.chip.verdict.on.v-fail{background:var(--danger);border-color:var(--danger);color:#fff}
.empty .filters.demo{justify-content:center;max-width:560px;margin:var(--sp-4) auto 0;gap:var(--sp-2)}
.empty .chip.demochip{padding:5px 14px;font-size:var(--fs-1)}
.qlink:hover{text-decoration:underline}
.panel>details>summary{padding:var(--sp-3) var(--sp-4)}

/* case-card status flag - token colours only */
.case-card{border-left-width:3px}
.case-card.s-ok{border-left-color:var(--ok)}
.case-card.s-warn{border-left-color:var(--warn)}
.case-card.s-danger{border-left-color:var(--danger)}
.case-card.s-none{border-left-color:var(--line)}
.case-card .row1{display:flex;justify-content:space-between;gap:var(--sp-2);align-items:baseline}

/* filter bar */
.filters{display:flex;flex-wrap:wrap;gap:var(--sp-1);margin-bottom:var(--sp-2)}
.chip.on{background:var(--accent);color:var(--accent-ink);border-color:var(--accent)}
input[type=search]{width:100%;padding:var(--sp-2) var(--sp-3);margin-bottom:var(--sp-2);
  font-family:var(--font-body);font-size:var(--fs-0);background:var(--bg-inset);color:var(--ink);
  border:var(--border-w) solid var(--line);border-radius:var(--radius-sm)}
.scoreboard{flex-wrap:wrap}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--ink-3);
  margin-right:var(--sp-1);vertical-align:middle}
.dot.ok{background:var(--ok)}

/* ══ Studio, re-pointed at US Bank's public brand palette ══
   The kit's token architecture is untouched - only the Studio skin's VALUES
   change, so every component keeps working.

   Status colours ARE re-pointed here, and the earlier note saying otherwise was
   wrong. Measured on this skin they are read as text on near-white: warn 2.68:1,
   ok 3.01:1, danger 4.38:1, all under the 4.5 AA floor at 13px bold. Same hues,
   darkened until they pass - which serves SKINS.md rule 3 rather than breaking
   it, because a status nobody can read is not read at a glance. */
[data-skin="studio"]{
  --bg:#F2F5F9;            /* canvas */
  --bg-raise:#FFFFFF;      /* cards */
  --bg-inset:#F7F9FC;      /* wells */
  --line:#D8DEE8;
  --ink:#101820;
  --ink-2:#43506B;
  --ink-3:#5B6472;         /* was #6B7280: 4.42:1 on the canvas, under the floor */
  --ok:#0E7A50;            /* was #1FA971 - 3.01:1 as text on white */
  --warn:#8A5A00;          /* was #D98E04 - 2.68:1 */
  --danger:#B3261E;        /* was #D64545 - 4.38:1; matches the existing Deny button */
  --accent:#0C2074;        /* US Bank navy */
  --accent-ink:#FFFFFF;
  --chip:#EDF1F8;
  --shadow:0 1px 2px rgba(16,24,32,.05), 0 8px 24px -14px rgba(16,24,32,.20);
}

/* ══ enterprise app chrome ══ */
.topbar{background:var(--accent);color:var(--accent-ink);border-bottom:0;
  padding:var(--sp-3) var(--sp-5);box-shadow:0 1px 3px rgba(16,24,32,.16)}
.topbar .product{color:var(--accent-ink);font-size:var(--fs-2);letter-spacing:.02em}
.topbar .t-muted,.topbar .meta{color:rgba(255,255,255,.78)}
.topbar .viewtog .chip{background:rgba(255,255,255,.12);border-color:rgba(255,255,255,.24);
  color:rgba(255,255,255,.88)}
.topbar .viewtog .chip.on{background:#FFFFFF;color:var(--accent);border-color:#FFFFFF}
.protochip{background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.3);
  color:#FFFFFF;border-radius:999px;padding:2px 10px;font-size:var(--fs-0);
  font-weight:700;letter-spacing:.06em;margin-left:var(--sp-3)}

.panel{border-radius:var(--radius);box-shadow:var(--shadow)}
.panel-head{background:var(--bg-raise);color:var(--ink);font-size:var(--fs-0);
  letter-spacing:.1em;border-bottom:var(--border-w) solid var(--line)}
.btn{border-radius:var(--radius-sm);font-weight:600}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#FFFFFF}
.btn.primary:hover{background:#0A1A5E;border-color:#0A1A5E}
.btn.approve{background:var(--accent);border-color:var(--accent);color:#FFFFFF}
.btn.approve:hover{background:#0A1A5E;border-color:#0A1A5E}
.btn.danger{background:transparent;border-color:#B3261E;color:#B3261E}
.btn.danger:hover{background:#B3261E;border-color:#B3261E;color:#FFFFFF}
.case-card{border-radius:var(--radius-sm)}
.case-card.active{box-shadow:0 0 0 2px var(--accent) inset;border-color:var(--accent)}
.chip.on{background:var(--accent);border-color:var(--accent);color:#FFFFFF}
.dcard{background:var(--bg-raise);border-left:4px solid var(--accent);box-shadow:var(--shadow)}
.stage{color:var(--accent)}


</style>
</head>
<body>
<div id="root"></div>
<script>
""" + script + AGENT_JS + body + """
</script>
</body>
</html>
"""


REQUIRED = ["esc","money","computeMPE","egStatus","profileOf","evalCaseFor","eventsFor",
  "getKey","saveKey","clearKey","dumpPrompt","getMode","setMode",
  "loadVerdicts","saveVerdicts","clearVerdicts","setVerdict","setEvalNote",
  "evalCaseList","loadLastRun","evalsRanNow","recordEvalRun","evalScoreboard",
  "fraudSignals","fraudChecks","fraudPanel","passFail","costPanel","nextBest","outcomeWord",
  "improvementCard","limitationsPanel",
  "bizTiles","verificationTable","docRequestTable","actionsStrip","nextActions",
  "stepUpPanel","orderDeepReport","buildDeepReport","deepSummary","toggleQueueAll",
  "askSummary","passDetail","renderKeepScroll","setDecisionNote","setDecisionDraft","liveAgreement",
  "sendViaOutlook","sourceName","costMetrics","efficiencyPanel",
  "activeGates","evaluateGates","scoreCase","missingMandatory","deriveBlockers","deriveVerified",
  "simulateCase","parseAgentOutput","estimateCost","caseContext","runLive","runCase","runAll",
  "verifyPolicyId","verifyRecordId","extractPolicyIds","citationTags",
  "draftFor","logRun","updateLog","decide","startEdit","cancelEdit","saveEdit","gateBlock",
  "badge","verdictBadge","decisionBadge","gatesTable","scoreTable","traceTable","fieldRows",
  "glanceStrip","verifiedBlock","blockersBlock2","rulesBlock","decisionGuide",
  "stage","contextHTML","decisionHTML","outputHTML","renderResult",
  "caseCards","logPanel","settingsHTML","sweepHTML","mainPanel","topbar","render","selectCase"]
_defs = re.findall(r"^function ([A-Za-z_$][\w$]*)\s*\(", html, re.M)
_dupes = sorted({d for d in _defs if _defs.count(d) > 1})
print("WARNING - defined twice (last wins): " + ", ".join(_dupes) if _dupes else "no duplicate function definitions")
_missing = [f for f in REQUIRED if ("function " + f) not in html and ("const " + f) not in html]
if _missing:
    raise SystemExit("BUILD FAILED - functions referenced but never defined: " + ", ".join(_missing))
print("smoke check: all", len(REQUIRED), "required functions defined")

out = B + "index.html"
open(out, "w").write(html)
print("wrote index.html:", round(os.path.getsize(out)/1024), "KB")
print("applications:", len(merchants), "| tool records:", sum(len(v) for v in tools.values()),
      "| events:", len(events), "| eval cases:", len(evals))
