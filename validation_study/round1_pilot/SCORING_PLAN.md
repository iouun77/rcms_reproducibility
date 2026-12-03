# RCMS blind validation: scoring plan

Fixed on 2026-11-24, before any agreement statistic or judgment was computed from the returned answer sheets.
Registered together with the sealed reference outcomes (selection_and_labels.csv).
The scoring script `score_validation.py` implements this plan.
Both files are hashed in SEAL_RECORD_2.txt.

## Amendment 1 (2026-11-24, before any statistic was computed)
- Three samples were added as batch 2 (V11-V13). Their families have free decryptors released by organisations outside the authors' organisation, listed on No More Ransom. Their reference outcomes were sealed before the batch was sent to the analysts.
- The samples scored are therefore V01-V13. Batch 2 answer sheets as first received are primary data, as in batch 1.
- The primary figures are computed over all 13 samples. Figures over V01-V10 alone are reported as secondary.
- All other rules of this plan are unchanged.

## Amendment 2 (2026-11-24, before any statistic was computed)
- The batch-1 answer sheets first received (A1 2026-11-23, A2 2026-11-24) did not follow the annotation guideline. They are set aside: they are not scored and are not reported. Their SHA-256 values remain in SEAL_RECORD_3 and SEAL_RECORD_4, so it can be checked that they were not altered.
- Both analysts annotate all thirteen samples (V01-V13) again under guideline v1.3. The answer sheets of this round, as first received, are the primary data; Sections 1-6 apply to them unchanged.
- The analysts saw the ten batch-1 samples once in the set-aside round. This is reported in the method and limitations of the paper.
- The reference outcomes, the field groups, the statistics and the scoring script are unchanged. This plan and the reference outcomes are hashed in SEAL_RECORD_4.txt, which supersedes SEAL_RECORD_3.txt.

## 1. Data
- **Primary data.** The answer sheets as first received:
  - A1: sha256 8b887ce8…fac13
  - A2: sha256 6903b58a…aacbc
- **Secondary data.** Values changed after the completion request of 2026-11-24 form a revised version.
  - It is scored the same way and reported as secondary.
  - Additions that only fill an Evidence note do not change any score.
- **Samples scored.** V01–V13 (Amendment 1). P00 was a practice sample and is not scored.
- **V01 input.** The analysts received the UPX-unpacked image of V01; this is reported in the method section.

## 2. Fields
The answer sheet holds 75 fields. `recovery.method.required_artifacts` is a judgment field in RCMS v1.0 (Definition 3), so it is excluded. That leaves 74 observation fields, grouped by their allowed values on the answer sheet.

| Group | Fields | Agreement measure |
|---|---|---|
| Categorical (closed enumerations, single value) | 53 | Cohen's κ (primary) |
| Categorical lists (`json-array of …`: symmetric algorithm, asymmetric algorithm, encryption extent) | 3 | Cohen's κ, value = the set of listed items |
| Integers (symmetric and asymmetric key size, KDF iteration count, KDF output size) | 4 | exact agreement (%) |
| Free text and structured text (file names, contact, extension/directory lists, function names, wrapping sequence, size policy, file marker, evidence.artifacts, RNG applied_to) | 14 | not scored for agreement; descriptive only |

## 3. Normalisation (applied identically to both analysts before any comparison)
1. **Trimming and case.** Values are trimmed. An enumeration token is matched to its allowed value case-insensitively.
2. **Lists.** A list written as comma-separated text is read as a list. Then:
   - order is ignored;
   - `["None"]`, `[]` and `None` are the same value;
   - a list holding only `Undetermined` or only `Not-Analyzed` is that state.
3. **Value states.** `None`, `Undetermined` and `Not-Analyzed` are categories in their own right.
4. **Invalid values.** A value outside the allowed values is kept as written and counts as its own category. No value is corrected by the authors.

## 4. Agreement statistics
- **Primary.** Pooled Cohen's κ over all (sample, field) pairs of the 56 categorical fields (13 × 56 = 728 pairs). Each category is qualified by its field, so a value can agree only with the same value of the same field.
- **Also reported:**
  - pooled κ per layer (L1, L2, L3, L4 observations);
  - raw percent agreement;
  - the median of per-field κ over the fields on which κ is defined (fields where both analysts used a single category everywhere are listed separately);
  - exact agreement on the 4 integer fields.
- **Confidence intervals.** Nonparametric bootstrap over the 13 samples, with 2,000 resamples and random seed 20261124. The interval is the 95% percentile interval.

## 5. Judgments
1. **Mapping each analyst's observations into a record:**
   - the 74 fields are copied to their RCMS paths;
   - the four `cond.*` prerequisite fields (keystream_reuse_confirmed, candidate_verifiable, seed_observable, file_encryption_key_verified) become `recovery.method.required_conditions`;
   - `cond.known_plaintext.candidate_observed` becomes `crypto.known_plaintext.availability` (Yes → Yes, otherwise Undetermined), which is not a rule input;
   - the Memory-Key prerequisite (no_reboot_heap_intact) was not on the answer sheet and is set to Undetermined;
   - the keyspace exponent is the recorded symmetric key size. It is read only when no path is indicated, in which case no predictable seed has been recorded.
2. **Computing the judgment.** The published rules (`evaluate_rules.py`, RCMS v1.0) compute the weakness indicators, the method and the assessment. Neither the authors nor the analysts set a judgment by hand.
3. **Reported comparisons:**
   - A1 versus A2 assessment class: agreement and κ;
   - each analyst versus the sealed outcome at the path level, where J ∈ {Full, Partial} ⇔ a public recovery path exists. A withheld judgment (Undetermined or Not-Analyzed) counts as non-agreement in the primary figure, and agreement over the decided samples is reported beside it;
   - the method class of every sample whose judgment is Full or Partial, set against the reference description.

## 6. What is not done
- No field is excluded, recoded or weighted after the statistics have been seen.
- The reference outcomes are not shown to the analysts.
- Disagreements are not adjudicated, and no consensus record replaces the two independent records in the reported figures.
