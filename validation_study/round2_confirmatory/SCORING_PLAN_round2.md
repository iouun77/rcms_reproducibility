# RCMS blind validation — Round 2 (confirmatory) scoring plan

Fixed on 2026-11-26, before any agreement statistic or judgment is computed from the Round-2 answer sheets,
and before the answer sheets are received. Registered together with the sealed reference outcomes
(`selection_and_labels_r2.csv`) and the frozen guideline v2 addendum
(`guideline_v2_addendum_ko`). This plan, the sealed outcomes, and the guideline are hashed in
`SEAL_RECORD_R2.txt`. The scoring script `score_validation.py` (unchanged from Round 1, run with the
Round-2 sample codes) implements Sections 2–5.

## 0. Status of Round 1 (disclosed, not discarded)
Round 1 (V01–V13, guideline v1) is reported in the paper as a **pilot**. It diagnosed that inter-analyst
reproducibility of the recovery judgment was bottlenecked at the L4 seed-observability determination,
which guideline v1 under-specified. Round 1 is not deleted: its answer sheets and sealed outcomes remain
in the reproducibility package, labelled as the pilot, with their SEAL hashes. Guideline v2 was written
from cryptographic first principles to operationalise that determination (4-step procedure), independently
of any sealed label. **Round 2 is the confirmatory study and the primary reported result.**

## 1. Design
- **Samples.** Ten held-out samples, codes W01–W10, none in the 24 design samples and none in the Round-1
  set, and none seen by either analyst before (confirmed by the PI). Codes are shuffled so stratum is not
  inferable from code order.
- **Strata (sealed).** 5 recoverable (a public recovery path exists) and 5 not-recoverable (no public
  recovery path), balanced by design.
- **Annotators.** Two co-authors, A1 (Lee Seunghyeon) and A2 (Cho Jungsik), annotate all ten samples
  independently and blind, under guideline v1 + v2 addendum. No practice sample (calibrated in the pilot).
- **Sealing.** The reference outcomes and the code→sample mapping are sealed by the PI (Kimoon Kim), who
  is not one of the two annotators, before the packages are dispatched. External, non-author sources only
  (No More Ransom / vendor / law-enforcement / published analyses); no cases from the authors' own
  organisation are used as a reference.
- **Samples delivered.** All ten are native (not code-packed), delivered as-is; no unpacking step is
  required. This is recorded in the method section.

## 2. Fields
Identical to Round 1. The answer sheet holds 75 fields; `recovery.method.required_artifacts` is a judgment
field (RCMS v1.0 Definition 3) and is excluded, leaving 74 observation fields.

| Group | Fields | Agreement measure |
|---|---|---|
| Categorical (closed enumerations, single value) | 53 | Cohen's κ (primary) |
| Categorical lists (`json-array of …`) | 3 | Cohen's κ, value = the set of listed items |
| Integers (symmetric/asymmetric key size, KDF iteration count, KDF output size) | 4 | exact agreement (%) |
| Free / structured text | 14 | not scored for agreement; descriptive only |

## 3. Normalisation
Identical to Round 1 (trim + case-insensitive enum match; lists order-insensitive with None/[]/["None"]
equated and single-state lists collapsed; None/Undetermined/Not-Analyzed are categories; invalid values
kept as written, never corrected by the authors).

## 4. Inter-analyst reliability (reproducibility)
- **Primary.** Pooled Cohen's κ over all (sample, field) pairs of the 56 categorical fields
  (10 × 56 = 560 pairs).
- **Also reported.** Pooled κ per layer (L1–L4); raw percent agreement; median per-field κ (fields with a
  single category everywhere listed separately); exact agreement on the 4 integer fields; assessment-class
  agreement and κ between A1 and A2.
- **Confidence intervals.** Nonparametric bootstrap over the 10 samples, 2,000 resamples, random seed
  **20261126**, 95% percentile interval.
- **κ interpretation.** Landis & Koch (1977) bands (see results-templates), fixed before results.

## 5. Validity vs sealed outcome — STRATIFIED (new in Round 2)
Each analyst's observations are mapped into a record and the published rules (`evaluate_rules.py`,
RCMS v1.0) compute the judgment, exactly as in Round 1 (Section 5 of the Round-1 plan). Neither authors
nor analysts set a judgment by hand. The judgment is then compared to the sealed stratum, **split by
stratum**:

- **Specificity (not-recoverable stratum, n = 5).** Proportion of not-recoverable samples on which the
  analyst's judgment does **not** over-claim recoverability, i.e. judgment ∈ {Infeasible, Undetermined,
  Not-Analyzed}. Its complement is the **false-positive rate** (judgment ∈ {Full, Partial} on a
  not-recoverable sample) — the safety-critical quantity, reported as the headline.
- **Sensitivity (recoverable stratum, n = 5).** Proportion of recoverable samples on which the analyst
  finds the path, i.e. judgment ∈ {Full, Partial}.
- **Abstention rule (fixed).** A withheld judgment (Undetermined/Not-Analyzed) counts as **not a false
  positive** on the not-recoverable stratum (safe → counts toward specificity) and as a **miss** on the
  recoverable stratum (→ against sensitivity). This asymmetry is intentional and stated in the paper.
  A "decided-only" sensitivity/specificity (excluding withheld judgments) is reported beside each.
- **Reporting unit.** Per analyst (A1 and A2), each stratum. The lower of the two analysts is used for the
  pre-registered scenario bands (Section 2 of results-templates).
- **Confidence intervals.** Wilson 95% interval for each proportion (n = 5). The intervals are wide and
  this is stated as a limitation; Round 2 is a focused confirmatory check, not a large-sample estimate.
- **Also reported.** A1-vs-A2 assessment agreement/κ (as in §4); and the method class
  (Hardcoded-Key / Key-Reuse / Weak-RNG / Static-IV / Memory-Key) of every sample judged Full or Partial,
  set against the reference's recovery basis.

## 6. What is not done
- No field is excluded, recoded or weighted after the statistics have been seen.
- **No rule and no guideline is revised after unblinding.** Guideline v2 is frozen before annotation.
- The reference outcomes are not shown to the analysts; analysts do not look up sample hashes externally.
- Disagreements are not adjudicated; no consensus record replaces the two independent records.
- The Round-1 → Round-2 comparison is reported as a disclosed pilot→confirmatory sequence, **not** as a
  causally attributed delta (sample set and guideline both differ); the confirmatory claim rests on
  Round-2's within-guideline figures.

## 7. Seal record
`SEAL_RECORD_R2.txt` records the SHA-256 of: this plan, `selection_and_labels_r2.csv`,
`code_to_sample_mapping_r2.json`, `guideline_v2_addendum_ko.docx`, and both analyst answer sheets as
returned (original submission, before any later edit). The PI seals the first four before dispatch; the
answer-sheet hashes are added when the sheets are returned. **No annotation time taken and no receipt
timestamp are recorded or reported** — only the content hashes, for integrity.

## 8. Keyspace-exponent mapping in confirmatory scoring (fixed before unblinding)
In computing each analyst's rule-derived judgment, `recovery.keyspace.exponent` is taken
as the recorded symmetric key size (`crypto.symmetric.key_size`), or Undetermined when that
field is blank (`score_validation.py`). The symmetric key size is a **conservative upper bound**
on the base-2 logarithm of the enumerable candidate space: the true candidate space is never
larger, so this mapping cannot turn an Infeasible case into a recoverable one. This mapping was
fixed before unblinding and is part of the frozen confirmatory procedure. A finer, evidence-based
candidate-space bound per sample (as defined in the manuscript, Section 4.2) would only lower the
exponent and is left to a separate exploratory analysis, reported apart from this pre-registered
confirmatory scoring.


## Engine-version provenance (added 2026-12-03, revision 8)

The confirmatory scoring in this plan was executed with the rule engine version frozen at seal time (pre-unblinding). The cryptographic-correctness corrections made in a later revision (P0-01 mode-aware keystream reuse; P0-02 K3 memory evidence; P0-03 Static-IV Full prerequisite; P0-04 seed predictability vs observability) were applied AFTER unblinding and did not alter the pre-registered scoring. Re-running `score_validation.py` with the corrected `evaluate_rules.py` reproduces all ten held-out assessment classes and every agreement statistic in `scores_round2.json` identically (assessment agreement 10/10, pooled kappa 0.70), so the confirmatory results are unaffected by the correction. The analyst-vs-analyst agreement statistics (pooled/per-field kappa, percent and integer agreement) are computed from the recorded field values and are engine-independent by construction.
