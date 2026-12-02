# Stage 1 v46 — Presentation emphasis on Condition B

Date: 02/12/2026 (Asia/Saigon).

The user explicitly finalized the presentation/report emphasis:
Condition B is the main focus of performance, response-bias, subgroup and
failure-case discussion, while remaining a post-hoc diagnostic. Condition A
remains the original primary frozen baseline and must still be reported as
such. This is a presentation decision, not a protocol amendment or retroactive
change to the experimental design. The prior chat script overemphasized A.

## Agreed narrative

Introduce A first in Methods, explain the observed format problems and why
B was added, then focus Results on B's complete 4,000/4,000 valid coverage.
Keep A as the original reference for output-format analysis and appropriate
robustness comparisons. Do not infer B-minus-A significance from overlap of
separate intervals, and do not attribute changes to prompt alone: output
instructions and the generation cap changed together (8 to32 tokens).

Full text-only and its CIs are already complete. Compare them with image B
under the matching text and generation budget. They are supplementary
two-task post-hoc analyses, not new RQs or four-task validation.

## Fifteen-minute presentation sequence

| Slide | Time | Content |
|---|---|---|
| 1 | 0:00–0:45 | Problem and paired EN–VI motivation |
| 2 | 0:45–2:00 | RQ1/RQ2 and why multiple metrics matter |
| 3 | 2:00–3:00 | Related work and scoped contribution |
| 4 | 3:00–4:30 | Data, QA and pairing controls |
| 5 | 4:30–5:45 | A frozen primary, B post-hoc; reason and changed factors |
| 6 | 5:45–7:15 | B RePOPE FPR/FNR/Yes Rate |
| 7 | 7:15–8:45 | B task accuracy and paired errors |
| 8 | 8:45–10:15 | B subgroups and failure cases; brief A/B format comparison |
| 9 | 10:15–11:45 | B versus text-only and constant-response behavior |
| 10 | 11:45–13:00 | Four I_BA contrasts and uncertainty |
| 11 | 13:00–14:00 | Limitations and reproducibility |
| 12 | 14:00–15:00 | Conclusions |

## Verified numbers for the revised script

- Qwen B RePOPE accuracy EN90.50%, VI82.00%; paired EN-correct/VI-wrong55
  versus EN-wrong/VI-correct4, not A's62 versus4. VI−EN gap−8.50pp.
- Qwen B FPR3.59%/4.58%, FNR15.65%/31.97%, Yes Rate43.17%/35.67% EN/VI.
  DeltaFPR+0.98pp, pointwiseCI95%[−0.33,2.58].
- Gemma B RePOPE FPR19.28%/20.92%; delta+1.63pp,
  pointwiseCI95%[−2.69,6.10]. Neither FPR interval excludes zero.
- Qwen B person subgroup:104rows,84positive; FN5/84EN and25/84VI.
  Object and wording are coupled; no causal person-recognition claim.
- Gemma B VSR VI predicts TRUE114/120 (95%), despite60/120 TRUE ground truth;
  VI accuracy50%. Format-valid and cross-language agreement do not ensure
  task correctness. Keep this separate from the RePOPE FPR question.
- Gemma A TallyQA VI117/120 invalid; B0invalid, accuracy54.17%.
  This motivates B but does not isolate prompt effects or prove universal
  improvement over A. B TallyQA EN51.67%, VI54.17% does not establish a VI
  advantage: gapCI95%[−5.00,9.17].
- Qwen RePOPE I_BA−10.23pp, CI95%[−12.97,−7.55], adjusted bounds
  [−13.77,−6.92]. Other three I_BA intervals include zero.

Source locators: v34/RESULTS_AND_DISCUSSION.md, v34/v2/tables/paired_en_vi.csv,
v34/v2/tables/binary_response_bias.csv, v39/completion.md and v44/ci.csv.

## Boundaries and next action

Only narrative/context documentation was added or updated. No Word, frozen
protocol, configs, GT, review data, predictions, CIs or historical reports
were rewritten; no tests/inference/bootstrap/Git publication this session.
M1/M2 and historical M3 deviation remain unchanged.

Use this decision when merging the three Word files and preparing slides.
The three Word artifacts are preserved snapshots; they have not yet been
merged or restyled around this emphasis. In results tables and slide titles,
label B explicitly as post-hoc. Keep full A results accessible in the report
or appendix, without suppressing contrary results.
