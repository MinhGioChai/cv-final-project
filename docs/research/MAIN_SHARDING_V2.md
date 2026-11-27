# Language sharding cho baseline main

Triển khai trên nhánh TV1 `work/main-qwen-en`, ngày 27/11/2026. Đây là thay đổi
execution selection; paired config vẫn có EN/VI và hai model, full grid 4.000.

```powershell
.venv/Scripts/python.exe scripts/run_main.py plan --config configs/baseline_v3_team_candidate_v2.yaml --model qwen --language en --smoke-per-task 2
.venv/Scripts/python.exe scripts/run_main.py run --config configs/baseline_v3_team_candidate_v2.yaml --model qwen --language en --dry-run
.venv/Scripts/python.exe -m pytest tests/test_main_sharding.py tests/test_baseline.py -q
```

Các lệnh trên chỉ CPU/preflight, không gọi model. Candidate chưa freeze nên
`--execute` phải bị chặn. Không dùng receipt v1 sau khi implementation SHA đổi.
Config final v2 và execution approval cần được TV5/người dùng chốt sau review.

## Đếm cells và smoke

- `--language en` hoặc `vi`: 1.000 expected cells/model trên main thật.
- Mặc định `both`: 2.000 cells/model, giữ hành vi cũ.
- Plan vẫn báo full grid 4.000; xem `execution_selection` để biết shard sẽ chạy.
- `--grid-output` luôn xuất full protocol grid, không tự đổi nghĩa thành shard.
- `--smoke-per-task 2 --language en`: 8 cells/model trên đủ bốn task.
  Full-shard missing sau smoke vẫn có thể là 992; bounded missing phải là 0.
- Không dùng `--max-cells` để cắt smoke. Không trộn smoke checkpoint vào full run.

## Resume và bảo toàn

Single-language identity bind ngôn ngữ, expected count và hash ordered cell IDs.
Resume cùng file với VI/both hoặc scope khác phải fail trước model load.
Resume chỉ chạy missing/explicit failed; generation thành công nhưng invalid
không tự retry. Mặc định `both` không thêm trường language_selection vào identity
để giữ cấu trúc cũ; implementation hash mới vẫn đòi freeze version mới.

Single-language default output dùng `qwen_en.jsonl`/`qwen_vi.jsonl`; paired vẫn
`qwen.jsonl`. Không đổi Prediction schema, labels, source data, model revision,
NF4/dtype, prompts, decoding hoặc processor. Code/source/approval evidence ở
[stage v27](../../reports/stage1/v27/completion.md).
