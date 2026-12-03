# RCMS held-out blind validation — study materials

This folder documents the held-out blind validation of RCMS in two rounds. The schema, the rules and the
24 design records are evaluated elsewhere in the reproducibility package; this folder concerns only the
validation by two independent analysts (co-authors who did not write the design records) on samples not
used to design the schema.

## round1_pilot/  (pilot, guideline v1)
A first round of thirteen held-out samples under the initial annotation guideline (v1.3). It is reported
in the paper as a **pilot**: it diagnosed that reproducibility of the recovery judgment was bottlenecked
at the Layer-4 seed-observability determination, which guideline v1 under-specified. It is retained for
transparency and is not the headline result.
- SCORING_PLAN.md, annotation_guideline_v1.3_KO.docx, answer_sheet_template.xlsx, score_validation.py
- answer_sheet_A1_returned.xlsx, answer_sheet_A2_returned.xlsx (as returned)

## round2_confirmatory/  (confirmatory, guideline v2)
The confirmatory study: ten held-out samples (W01–W10), five with a public recovery path and five without,
stratified and balanced, with reference outcomes sealed by the PI (who did not annotate) from sources
outside the authors' organization. The guideline was refined into a four-step seed-observability procedure
(guideline_v2_addendum_ko.docx), frozen before annotation. The two analysts annotated independently after a
brief shared setup. **No rule and no guideline was changed after unblinding.**
- SCORING_PLAN_round2.md, results_templates_round2_ko.md (both frozen before results)
- selection_and_labels_r2.csv (sealed reference outcomes), code_to_sample_mapping_r2.json
- guideline_v2_addendum_ko.docx, score_validation.py, SEAL_RECORD_R2.txt
- answer_sheet_round2_A1.xlsx, answer_sheet_round2_A2.xlsx (as returned)
- scores_round2.json (computed by score_validation.py)

## Headline results (Round 2, Section 6.3 and Table 15 of the paper)
- Inter-analyst pooled Cohen's κ = 0.70 (95% CI 0.55–0.79); by layer 0.78 / 0.32 / 0.88 / 0.64 (L1–L4);
  integer-field exact agreement 93%; rule-derived assessment agreed on all ten samples.
- Against the sealed outcomes: negative-reference agreement 5/5 on the no-recovery stratum (no positive recovery verdict there). Of the five
  recoverable samples, three are recoverable only by external key availability (released/seized keys,
  memory) and were returned Infeasible for the released-key and seized-key cases and Undetermined for the in-memory-key case (memory recovery is operational, outside the static scope); the two genuine-weakness samples were classified
  reproducibly but their recovery verdict stayed conservative (Undetermined).

The sample binaries are not distributed. To reproduce the statistics, run score_validation.py on the two
answer sheets with selection_and_labels_r2.csv and the published rules (evaluate_rules.py).
