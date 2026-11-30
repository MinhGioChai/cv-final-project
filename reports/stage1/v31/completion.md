# Qwen VI local — COMPLETED

Ngày30/11/2026. Người dùng explicit yêu cầu chạy nốt QwenVI; giữ nguyên baseline QwenEN.
Đã chạy8/8smoke valid và1.000main: 993valid/7invalid/0failed/0missing.
Tổng1.008generation calls đo được; không rerunQwenEN/Gemma hoặc retryinvalid.

| Dataset | VI correct/expected | VI accuracy | EN accuracy (giữ nguyên) | Paired disagreement / valid pairs |
|---|---:|---:|---:|---:|
| repope | 490/600 | 81.67% | 91.33% | 66/600 |
| vsr | 83/120 | 69.17% | 78.33% | 31/120 |
| tallyqa | 86/120 | 71.67% | 80.83% | 19/113 |
| oxford_pet | 133/160 | 83.12% | 84.38% | 2/160 |

RePOPE VI FPR=0.042483660130718956, FNR=0.3299319727891156, YES=210/600. Complete-case paired ΔFPR(VI−EN)=0.9803921568627451pp; chưa CI, không claim ý nghĩa thống kê.

VI latency p50/p95(ms): 889.9801500083413 / 1214.8761349992126; peak allocatedMiB 2849.58837890625.
Timing không phải controlled throughput benchmark; retained cold first cells, smoke process riêng.

## Provenance và scope

Protocol `37227b8862f04b3ec050e47472de679bf38ec7a6751c61edc81ed08c0e01d546`, release01ccfed75bf71764c6ddd0f727c5f145fdd4946c, code_dirty=false.
NF4FP16, revision66285546…, prompt baseline/max_new_tokens8, OptionB giữ sourceRGB trước processor200704/401408. Không dùng Gemma format prompt32.
QwenEN vàVI có run_config_hash riêng theo ngôn ngữ; từng shard được audit exactcell/source/prompt/GT/schema rồi chuyển Observation/PairedSample để dùng scorer hiện có. Không rewrite raw hoặc ép hash giống nhau.
1657protected files nguyênSHA; ảnh/source/review/receipt/EN/Gemma cũ không đổi. I/O storage recovery events: 0; events/calls có receipt riêng.
22sharding tests thực chạy phiên này passed6,03s. Các suite589/20cũ không tính lại. CPU scores dùng scorer hiện có, không GPUcalls khi analysis.

## Artifacts và bước tiếp

- Kiểm tra raw sau run: cả7invalid đều TallyQA trả sốâm (sáu`-1`, một`-2`),
  `INVALID_FORMAT` theo parser yêu cầu số nguyên không âm. Không giống lỗi
  giải thích dài của Gemma; không clamp về0, lấy trị tuyệt đối hoặc retry.
- Main raw/meta/summary/CSV private: `results/main/local/tv2_qwen_vi_main_v2/`.
- Smoke riêng: `results/main/local/tv2_qwen_vi_smoke_v2/`.
- `qwen_paired_descriptive.json`, `final_verification.json`, authorization/preflight/invocation/console/calls ở stagev31.
- User authorization30/11 bổ sung VI, giữ receipt/ENapproval cũ; không freeze lại protocol.
- Baseline main đủ4.000recorded cells khi tính originalGemma2.000; Gemma139invalid vẫn giữ. DiagnosticGemma2.000 riêng không thay baseline.
- M1/M2không đổi; không tự đánh globalM3pass khi Gemma baseline smoke từng13/16valid. Còn compatibility bridge Gemmav1/v2, fullpairedCI/erroranalysis/report/slides.
- Không RQ3/RQ4/training hoặc main prompt mới. Lệnh model: pinned `scripts/run_main.py run --config configs/baseline_v3_team_final_v2.yaml --model qwen --language vi --platform local --run-id tv2_qwen_vi_main_v2 --execute`.
- Outer guard chỉ giữ/retry exactstoragebuffer, không sửa frozen functions; parent không đọc live checkpoint. Lệnh/evidence thật ở main_invocation.json và guardhelper.
