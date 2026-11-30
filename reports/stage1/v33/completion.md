# Paired EN–VI image-cluster CI95%

Đã tính trên8.000outputs đã lưu,0modelcalls. A làprimary; B posthoc. Đơn vịpp, hướngVI−EN.
Percentile95%,5.000resamples/seed42; cluster namespace+imageID, pooled-row weighting.
Pointwise intervals, khôngmultiple-comparison correction/p-value/equivalence test.

| Condition | Model | Dataset | Metric | Δpp | CI95% pp | Rows/images | Excludes0 |
|---|---|---|---|---:|---|---:|---|
| A | qwen | repope | delta_fpr_pp | 0.98 | [-0.66, 2.68] | 306/257 | False |
| A | qwen | repope | delta_accuracy_pp | -9.67 | [-12.22, -7.14] | 600/383 | True |
| A | qwen | vsr | delta_accuracy_pp | -9.17 | [-18.33, 0.00] | 120/120 | False |
| A | qwen | tallyqa | delta_accuracy_pp | -9.17 | [-15.83, -2.50] | 120/120 | True |
| A | qwen | oxford_pet | delta_accuracy_pp | -1.25 | [-3.12, 0.00] | 160/160 | False |
| A | qwen | tallyqa_117 | delta_accuracy_pp | -9.40 | [-16.24, -2.56] | 117/117 | True |
| A | gemma | repope | delta_fpr_pp | -1.63 | [-5.23, 1.94] | 306/257 | False |
| A | gemma | repope | delta_accuracy_pp | -1.17 | [-3.52, 1.16] | 600/383 | False |
| A | gemma | vsr | delta_accuracy_pp | -6.67 | [-15.00, 1.67] | 120/120 | False |
| A | gemma | tallyqa | delta_accuracy_pp | -44.17 | [-53.33, -35.00] | 120/120 | True |
| A | gemma | oxford_pet | delta_accuracy_pp | -5.62 | [-10.62, -1.25] | 160/160 | True |
| A | gemma | tallyqa_117 | delta_accuracy_pp | -43.59 | [-52.99, -35.04] | 117/117 | True |
| B | qwen | repope | delta_fpr_pp | 0.98 | [-0.33, 2.58] | 306/257 | False |
| B | qwen | repope | delta_accuracy_pp | -8.50 | [-10.97, -6.15] | 600/383 | True |
| B | qwen | vsr | delta_accuracy_pp | -6.67 | [-16.67, 2.50] | 120/120 | False |
| B | qwen | tallyqa | delta_accuracy_pp | -4.17 | [-10.83, 1.67] | 120/120 | False |
| B | qwen | oxford_pet | delta_accuracy_pp | -2.50 | [-6.25, 0.62] | 160/160 | False |
| B | qwen | tallyqa_117 | delta_accuracy_pp | -4.27 | [-11.11, 1.71] | 117/117 | False |
| B | gemma | repope | delta_fpr_pp | 1.63 | [-2.69, 6.10] | 306/257 | False |
| B | gemma | repope | delta_accuracy_pp | -1.50 | [-4.11, 1.02] | 600/383 | False |
| B | gemma | vsr | delta_accuracy_pp | -8.33 | [-15.00, -2.50] | 120/120 | True |
| B | gemma | tallyqa | delta_accuracy_pp | 2.50 | [-5.00, 9.17] | 120/120 | False |
| B | gemma | oxford_pet | delta_accuracy_pp | -5.00 | [-9.38, -1.25] | 160/160 | True |
| B | gemma | tallyqa_117 | delta_accuracy_pp | 1.71 | [-5.13, 8.55] | 117/117 | False |

## Diễn giải và giới hạn

ΔAccuracy âm nghĩa là VI thấp hơnEN theo scoring toànexpected. ΔFPR dương nghĩa VI cóFPR cao hơnEN trên cùngnegativepairs.
CI chứa0 không chứng minh hai ngôn ngữ tương đương. CI không chứa0 là bằng chứng ở mức interval pointwise theo phương pháp đã chốt, không tự suy thành kết luận đồng thời cho tất cả comparisons.
GemmaA TallyQA VI117invalid: CIAccuracy đo hiệu quả theo giao thức, không chỉ năng lực đếm. MAE/valid-only cầncoverage; không diễn giải3valid như120mẫu.
Đây là CI conditional trên tập đã chọn vàcomplete-caseframe củaFPR; không phản ánh đầy đủ lỗi dịch/label/model-training uncertainty hoặc toàn bộ population.
Chưa tính CI hiệu ứngB−A hoặc modelQwen−Gemma; không suy chúng từ overlap/non-overlap haiCI. Prompt vàbudget cùngđổi, khôngcausalclaim riêng.

Artifacts: `results/analysis/condition_ci_v1/ci.json`, `ci.csv`, `paired_rows.json`.
Command: `.venv-infer/Scripts/python.exe -X utf8 scripts/compute_condition_ci.py`.
Source raw/exports/manifest/protocol/parser được giữ nguyên; checksum trước/sau đã kiểm. Frozenstatistics.py không sửa.


## Tests và file thay đổi

Thực chạy `python -m pytest tests/test_statistics.py tests/test_condition_ci.py -q`:
18passed/0,17s, [JUnit](ci_tests.xml). Không chạy lại các suite cũ hoặc model.
Newcode: `scripts/compute_condition_ci.py`, `tests/test_condition_ci.py`;
reports stagev33, derivedoutputs condition_ci_v1, README/completion cậpnhật.
Frozen statistics/evaluate/parser/runtime, modeloutputs/review/GT/mainconfig
vàv1/v2receipts không sửa. Reproduction: dùng `--version v2` để giữ outputv1
nếu muốn replay5.000/seed42; đừng overwrite artifacts lịch sử.
