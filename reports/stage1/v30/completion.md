# Gemma format diagnostic — COMPLETED

Analysis UTC 2026-11-29T17:20:10.500637+00:00. Scope hậu nghiệm riêng, không thay main baseline.
Newformat: 2000/2.000 recorded, 2000 valid, 0 invalid, 0 failed, 0 missing. Stop reason: None.

Oldbaseline replication: 16/16 recorded; 16 raw identical với received; 3 invalid. Đây là đối chứng nhỏ, không phải kiểm chứng toàn2.000oldcells.

| Language/task | Recorded/expected | New valid | New invalid | Missing | Old invalid→new valid | Both-valid flips |
|---|---:|---:|---:|---:|---:|---:|
| en:counting | 120/120 | 120 | 0 | 0 | 20 | 16 |
| en:fine_grained | 160/160 | 160 | 0 | 0 | 2 | 3 |
| en:object_existence | 600/600 | 600 | 0 | 0 | 0 | 26 |
| en:spatial | 120/120 | 120 | 0 | 0 | 0 | 16 |
| vi:counting | 120/120 | 120 | 0 | 0 | 117 | 1 |
| vi:fine_grained | 160/160 | 160 | 0 | 0 | 0 | 10 |
| vi:object_existence | 600/600 | 600 | 0 | 0 | 0 | 42 |
| vi:spatial | 120/120 | 120 | 0 | 0 | 0 | 26 |

Newformat latency p50/p95(ms): 7293.548000001465 / 15947.640925001906; peak allocated(MiB): 5721.39501953125. Observational, không hardware-controlled comparison.

## Diễn giải và gates

Giữ riêng invalid/failed/missing và khác biệt đáp án. Các transition strict-not-correct bao gồm invalid, không đồng nghĩa đếm sai nội dung.
Cùng source images/GT/revisions/NF4BF16/B/processor/greedy/parser; prompt instruction và budget8→32 cùng đổi. Không quy mọi khác biệt cho một yếu tố hoặc thao tác thành viên.
Baseline/prior receipts/review/GT/received evidence giữ nguyên theo protected hashes. M1/M2 không thay; diagnostic không tự hoàn thành global M3 hoặc thay frozen main.
20targeted tests runner+analyzer đãpass sau sửa task lookup, cóJUnit riêng. Lần autoanalysis đầu lỗi lấy task từ Cell, giữ nguyên log/receipt và sửa riêng analyzer; không chạy lại model. Phiên analysis0GPUcalls. Không đếm old16 trong2.000newformatcells.

## Artifacts

- Autoanalysis đầu exit1 được giữ nguyên ở `analysis_invocation.json`/`analysis_console.log`;
  CPU recovery **exit0**, xem [receipt](analysis_recovery_invocation.json) và
  [stdout](analysis_recovery_console.log). Không có GPU rerun trong recovery.
- Raw/meta/summary/comparison CSV private: `results/diagnostics/gemma_format_check_v1/`.
- Metrics/provenance: `reports/stage1/v30/final_analysis.json`.
- GPU command/exit/stdout: `gpu_invocation.json`, `gpu_console.log`.
- Protected hashes before/after: `protected_artifacts_before.json`, `protected_artifacts_after.json`.
- Config/prompts/runner/tests: xem `docs/research/GEMMA_FORMAT_CHECK_V1.md`.
- Tái lập analysis trên output version mới: `.venv-infer/Scripts/python.exe -X utf8 scripts/analyze_gemma_format_check.py`.
- Đừng rerun inference để sửa các invalid đã đo. QwenVI/pairedP0/report vẫn cần hoàn tất.
