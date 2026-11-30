# Qwen Condition B diagnostic v1

Task do người dùng cung cấp ngày30/11/2026: chạy2.000Qwen cells với **đúng**
template revised/32tokens đã dùng cho Gemma. Đây là post-hoc diagnostic,
Condition A vẫn là primary baseline. Condition A/B ở đây là prompt/budget;
cả hai đều dùng image preprocessing Option B (original RGB trước processor).

## Source và điều kiện

- Prompt source giữ nguyên: `configs/prompts_gemma_format_check_v1.yaml`.
- Prompt SHA256: `48ac454c295aa78206fb0ffe7f2b68a6e8bbbfe0f764f32cda95a433e4eba9cd`.
- Config: `configs/diagnostics/qwen_condition_b_v1.json`.
- Runner: `scripts/run_qwen_condition_b.py`, tái sử dụng frozen MainAdapter,
  strict parser/scorer và checkpoint helpers của Gemma diagnostic hiện có.
- Exact2.000renderedprompts được đối chiếu với rawGemmaB; không reword cho Qwen.
- Giữ Qwen revision66285546…, NF4/FP16/eager/seed42/greedy/batch1,
  cùng1.000sampleIDs/GT/ảnh/ENVI, pixelbudget200704/401408/chattemplate structure.
- Chỉ instruction và max_new_tokens8→32 thay đổi. Không tokenmask/systemprompt/
  assistantprefill mới, không sửa parser hoặc retryinvalid.
- M1/M2 source baseline vẫn kiểm trước load; không sửa main freeze hoặc GemmaB.

## Lệnh và checkpoint

```powershell
# Preflight + audit existing checkpoints; zero model-generation calls
.venv-infer/Scripts/python.exe -X utf8 scripts/run_qwen_condition_b.py

# Fresh execution; stopped if incompatible/existing run is detected
.venv-infer/Scripts/python.exe -X utf8 scripts/run_qwen_condition_b.py --execute

# Missing-only resume, only when interruption occurred and fingerprints match
.venv-infer/Scripts/python.exe -X utf8 scripts/run_qwen_condition_b.py --execute --resume

# Detached overnight launcher used for this experiment
.venv-infer/Scripts/python.exe -X utf8 reports/maintenance/2026-11-30/launch_qwen_condition_b.py
```

**Run này đã hoàn tất; không chạy lại các lệnh execute chỉ để xem kết quả.**
Smoke riêng16cells:2samples/task×ENVI; full riêng2.000cells, không reuse smoke.
Invalid trong smoke là quan sát hợp lệ; gate yêu cầu đủcoverage/raw/parser/
successfulgeneration, không yêu cầu allcorrect hoặc allvalid.

Outputs dưới `results/diagnostics/qwen_condition_b_v1/`:

- `smoke/qwen.jsonl`, `.meta.json`, `.summary.json`.
- `full/qwen.jsonl`, `.meta.json`, `.summary.json`.
- `status.json`, `preflight.json`, startup sleep-guard receipt.

Mỗi cell được append, flush vàfsync; metadata dùng bounded atomic replacement.
Corrupt/partial lines, duplicate IDs hoặc khác config/code/model/environment
phải dừng và giữ file; không tựrepair raw. Các failedattempt không tựretry;
load/OOM failures dừng, không fallbackprecision/offload/processor.

Detached process được xác minh còn sống qua phiên lệnh khác. Native Windows
sleep request chỉ có hiệu lực lúc worker sống, không sửa persistentpowerplan;
màn hình có thể tắt. Khi cần chạy quađêm, cắm sạc, không tắt máy/nhấnSleep/gập
máy gâySleep. Nếu nativeguard không dùng được, đặt Sleep khi cắm sạc thànhNever.

## Evidence và phân tích

`reports/stage1/v32/` lưu attachmentauthorization/SHA, preflight, Git/source
pins, launch/worker PIDs, actual commands/logs, protectedfilesSHA, tests vàvalidation.
Preflight draft đầu bị chặn vì chép thiếu hash, đã sửa theo receipt gốc trước
mọi modelcall. Source runner/config không sửa sau launch.

GPU thực:16/16smoke và2.000/2.000full valid;0failed/missing/OOM; full1.000EN+
1.000VI; tổng2.016generationcalls của invocation, không gồm pilot/oldruns.

`scripts/analyze_conditions.py` chỉ CPU, tái sử dụng scorer hiện có; exports
`results/analysis/conditions_ab_v1/latest.json` trỏ phiên metrics/CSV8.000actual
experimentalcells (A4.000+B4.000), loại toàn bộ extra smoke/replication.
Gồm all/valid-onlyaccuracy, coverage, pairedENVI/correctness, A/Bflips,
RePOPEFPR/FNR/YES, countingEM/MAE vàTally120/117sensitivity.

Autoanalysis đã tạo đủ exports nhưng lỗi ở optionalcompletionanchor; source/log
ban đầu được giữ, sửa riêngcontextupdater và phục hồi từvalidation đã có,
không chạy lại GPU hoặc tính lại các metrics đã xong.

Không coi B là improvedreplacement, không quy tác động riêng prompt/token,
không inference statisticalsignificance khi chưaCI. Baseline image-clusterCI
và fullreport vẫn thực hiện độc lập. Không RQ3/RQ4/training mới.
