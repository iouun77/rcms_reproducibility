# 2라운드(공식) 결과 반영 틀 — 2026-11-26 작성, 결과 계산 전 동결

결과가 나오기 전에 해석 기준과 문장 틀을 고정한 문서다. 결과를 본 뒤 기준이나 문장 방향을 바꾸지 않는다.
층당 n=5라 신뢰구간이 넓다는 점을 처음부터 전제로 둔다(확정 확인용 소표본). 1라운드는 **시범(파일럿)**,
2라운드가 **공식 결과**임을 모든 문장에서 유지한다.

## 1. 절차
1. PI(봉인 해제 후):
   `python3 score_validation.py A1_r2.xlsx A2_r2.xlsx selection_and_labels_r2.csv evaluate_rules.py > scores_r2.json`
   (SAMPLES를 W01–W10으로 둔 2라운드용 실행. 스크립트 로직은 1라운드와 동일.)
2. 층화 수치(민감도·특이도·위양성)는 `scores_r2.json`의 `judgments`에서 봉인 층 기준으로 집계
   (복구가능=민감도 분모, 복구불가=특이도 분모). Wilson 95% 구간.
3. 아래 자리표시에 국·영 문장을 붙인다(빨간색). 자동 기입 없음, 사람이 확인 후.

| 위치 | 넣을 것 |
|---|---|
| 초록 검증 문장 | `abstract`(30단어 이하) — κ + 특이도·민감도(층화) 한 문장 |
| 6.3절 검증 문단 | `6.3` — 재현성(κ, 계층별) + 층화 민감도/특이도(위양성 강조) + 시나리오 해석 문장 |
| Table(검증) | 계층별·통합 κ[95% CI], 정수 일치, 그리고 **층화 표**: 복구불가 특이도(A1·A2, 위양성 수), 복구가능 민감도(A1·A2) |
| 결론 | `conclusion` |
| 한계 | `limitation` — 층당 5개라 구간이 넓음 + 1라운드 시범·2라운드 공식, 델타는 인과 아님 |

## 2. 고정한 해석 기준 (결과 전 동결)

### (a) κ 수준 — 재현성
Landis & Koch(1977): 0.81↑ almost perfect / 0.61–0.80 substantial / 0.41–0.60 moderate /
0.21–0.40 fair / 0–0.20 slight / 0 미만 poor. 사용 시 참고문헌:
J.R. Landis, G.G. Koch, Biometrics 33(1) (1977) 159–174, https://doi.org/10.2307/2529310.

### (b) 특이도 시나리오 — 복구불가 층(n=5), **두 분석자 중 낮은 쪽** 기준 (안전 핵심)
- **strong (5/5, 위양성 0):** "개정 지침 하에서 두 분석자 모두 실제 복구불가 검체 어디에서도 복구가능으로
  과잉판정하지 않았다(위양성 0). 1라운드에서 재현성을 깨뜨린 시드 과신이 지침 보강으로 제거되었다."
- **adequate (4/5):** "대부분의 복구불가 검체에서 과잉판정을 피했다. 남은 위양성 1건은 규칙을 고치지 않고
  관측·지침·규칙 중 어디에서 비롯됐는지 검체별로 분석해 공개한다."
- **weak (3/5 이하):** "위양성이 지침 보강 후에도 남았다. 관측된 그대로 보고하고, 봉인 해제 후 규칙을 고치지
  않은 채 원인을 검체별로 분석한다."

### (c) 민감도 시나리오 — 복구가능 층(n=5), 낮은 쪽 기준
- **strong (4/5 이상):** "실제 복구가능 검체 대부분에서 복구 경로를 찾아냈다."
- **adequate (3/5):** "복구가능 검체의 과반에서 경로를 찾아냈고, 놓친 검체는 어느 관측에서 갈렸는지 공개한다."
- **weak (2/5 이하):** "복구가능 검체에서 경로를 자주 놓쳤다(보수적 방향). 관측된 그대로 보고한다."

### (d) 결합 헤드라인 규칙
한 문장 안에 (1) 재현성 κ[구간]과 그 Landis-Koch 표현, (2) **특이도=안전 지표를 먼저**, (3) 민감도 순으로.
유보(Undetermined)는 복구불가 층에서는 안전(특이도에 포함), 복구가능 층에서는 놓침(민감도에 불리)으로
계산했음을 6.3절에 명시. "결정분만" 민감도·특이도를 괄호로 병기.

### (e) 1라운드 처리 (고정)
1라운드는 지침 v1 하의 시범으로 보고. 병목(seed-observability)을 진단→v2로 보강→2라운드 확정이라는
**공개된 순서**로 서술한다. 1라운드와 2라운드의 차이를 **인과적 델타로 주장하지 않는다**(검체·지침이
동시에 달라짐). 확정 주장은 2라운드의 동일 지침 내 수치에 근거한다.

## 3. 결과와 무관하게 해야 할 일
- 재현성 패키지에 **두 라운드 모두** 공개: 1라운드(파일럿 라벨)·2라운드 답안지(처음 받은 원본), 봉인 기준
  결과, `SEAL_RECORD_R2.txt` 해시 대조.
- 2라운드 불일치 검체는 판정을 가른 관측 필드(특히 L4 전제조건)와 함께 검체별로 공개.
- 봉인 해제 후 규칙·지침·필드 정의를 바꾸지 않는다.
- 리뷰 의견 대장의 검증 관련 '예정' 항목을 결과 반영 후 '완료'로 변경.

## 4. 문장 자리표시 (스켈레톤, 수치는 봉인 해제 후)
- **abstract(EN/KO):** "On ten held-out samples (5 recoverable / 5 not), two analysts annotated blind under
  the refined guideline; field agreement was κ = [κ], and the rule-derived judgments [specificity wording:
  avoided over-claiming on R/5 unrecoverable samples] and recovered the path on S/5 recoverable samples."
- **6.3:** 재현성(κ, 계층별) → 특이도(위양성 n, A1·A2, Wilson CI) → 민감도(A1·A2, CI) → (b)(c) 시나리오
  문장 → 유보 계산 규칙 1문장 → 불일치 검체별 공개 언급.
- **conclusion:** 재현성 + 특이도(안전) + 민감도 한 문장.
- **limitation:** "Round 2 uses ten held-out samples, five per stratum, so the sensitivity and specificity
  carry wide (Wilson 95%) intervals; Round 1 was a pilot under the earlier guideline and the two rounds
  differ in both samples and guideline, so their difference is reported descriptively, not as a causal
  effect."
