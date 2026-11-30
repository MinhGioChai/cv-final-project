# Gemma: kiểm tra định dạng sau khi nhận baseline

Ngày 29/11/2026, người dùng yêu cầu chạy lại đầy đủ Gemma EN/VI trên máy mình,
chuẩn bị prompt rõ hơn và kiểm tra khả năng lỗi setup. Đây là diagnostic hậu nghiệm
được yêu cầu riêng, không thay benchmark chính, không phải RQ mới.

## Phạm vi cố định

- Cùng 1.000 mẫu đã QA /783 ảnh, cả EN và VI; không sửa ground truth/review.
- Giữ `google/gemma-3-4b-it` revision `093f9f388b31de276ce2de164bdc2081324b9767`,
  NF4/BF16, eager, seed42, greedy/batch1; không CPU offload hoặc fallback precision.
- Option B: original RGB → cùng processor896x896, use_fast=false, pan-and-scan=false.
- Cùng strict parser, không tự lấy số trong câu, không constrained decoding hoặc retry invalid.
- Source adapters/QA/protocol lấy từ pinned runtime `exports/qwen_en_runtime_v2`.
  `build_plan` vẫn kiểm M1/M2 và source hashes trước model loading.

Các thay đổi được công khai trong run mới: instruction về output-format rõ hơn
và `max_new_tokens=32` thay8. Không dùng ground truth làm gợi ý, không thêm ví dụ
có nhãn, không đổi nội dung câu hỏi. Đây là thay đổi đồng thời hai yếu tố;
không kết luận riêng prompt hay token budget là nguyên nhân của mọi thay đổi.

## Thứ tự chạy và điều kiện dừng

1. Load pinned Gemma thật trên RTX3060Laptop6GB, offline từ cache đã có.
2. Replicate16cells theo **prompt/budget8 cũ**: hai sample IDs đầu mỗi task,
   mỗi sample EN/VI. So sánh raw/parsed với kết quả nhóm gửi. Invalid tại đây
   được giữ để kiểm tra tái lập, không tự retry.
3. Chạy16cells đó với prompt mới và budget32.
4. Chỉ nếu cả16new-formatcells valid, chạy1.984cells còn lại: tổng2.000cells
   với prompt mới. Không chạy lại16cells đã đo ở bước3.

Tối đa2.016generation calls trong một run hoàn tất, không warm-up ẩn. Nếu load
hoặc generation fail/OOM/nonfinite, lưu bằng chứng và dừng, không tự thay config.
Nếu smoke prompt mới còn invalid, dừng trước fullrun; không hứa zero-invalid
cho toàn tập chỉ từ prompt hoặc smoke. Sau lỗi có thể cần nhóm quyết định bước
tiếp; không tự retry failed/invalid để đạt kết quả đẹp.

## Lệnh

```powershell
# CPU preflight; không gọi model
.venv-infer/Scripts/python.exe -X utf8 scripts/run_gemma_format_check.py

# Run riêng đã được người dùng yêu cầu; không sửa config main
.venv-infer/Scripts/python.exe -X utf8 scripts/run_gemma_format_check.py --execute

# Chỉ khi bị ngắt ngoài ý muốn, chưa có failed record và cùng toàn bộ fingerprints
.venv-infer/Scripts/python.exe -X utf8 scripts/run_gemma_format_check.py --execute --resume
```

Lần chạy thực tế được parent helper ghi stdout/stderr và invocation vào
`reports/stage1/v30/`; không đọc checkpoint khi producer còn chạy.
Sau khi producer kết thúc, watcher chỉ chạy CPU analysis/kiểm checksum và đóng
ZIP riêng; không tự launch hoặc retry model. Nếu cần chạy analysis thủ công:

```powershell
.venv-infer/Scripts/python.exe -X utf8 scripts/analyze_gemma_format_check.py --update-context
```

Không chạy lệnh này khi GPU producer còn ghi checkpoint; không overwrite
report/ZIP analysis đã tồn tại. Tests runner+analyzer khi setup:19passed;
sau sửa lỗi task lookup trong analyzer:20passed, JUnit stagev30.

**Kết quả30/11:**2.000newformatcells đềuvalid;0invalid/failed/missing. Old16cells
replication có16/16rawresponses trùngreceived, bao gồm3invalid cũ. Modelrunexit0;
autoanalysis đầu lỗi lấy task từCell, đã sửa riêng CPUanalyzer, không rerunGPU.
Xem `reports/stage1/v30/completion.md` và `analysis_recovery_invocation.json`.
Đây vẫn là diagnostic riêng; Accuracy không cải thiện đồng loạt theoformat.

Các prerequisites gồm pinned clone v2 và private inputs đã restore theo SHA,
Gemma cache/license đã có, inference environment pin transformers4.57.1.
Không copy source v1 trong master đè runtime v2. Xem kết quả restore ở stagev28.

## Artifacts và diễn giải

Config diagnostic: `configs/diagnostics/gemma_format_check_v1.json`.
Prompt diagnostic: `configs/prompts_gemma_format_check_v1.yaml`.
Authorization riêng: `reports/stage1/v30/authorization.json`.
Output private: `results/diagnostics/gemma_format_check_v1/` chứa metadata,
rawJSONL, summary, model-load/error evidence. Không nạp vào collector main.

Mỗi cell giữ phase, baseline_cell_id, prompt_text/hash, sample/language/task,
image/source hashes, GT, token budget, raw/parsed/valid/error, correctness,
latency/VRAM, input dimensions và token/logit trace. Run metadata chứa full
source protocol, fingerprints/config/prompt/runner hashes và môi trường.
Append/fsync từng cell; checkpoint hỏng hoặc khác identity phải dừng, không
âm thầm repair hoặc reuse không tương thích.

Giữ riêng ba loại: sai nội dung, sai định dạng, lỗi thực thi. Kết quả định dạng
đẹp hơn không chứng minh năng lực thị giác cải thiện. Hardware khác bạn cùng
nhóm nên không coi latency khác là tác động chỉ của prompt. Replication nhỏ
không chứng minh source của người khác có lỗi, đặc biệt khi recorded source
fingerprints hiện đã khớp master.

Không sửa hoặc freeze lại main; không thay kết quả frozen bằng diagnostic.
Nếu muốn dùng prompt mới làm baseline chính cho cả hai model/ngôn ngữ, cần
quyết định protocol/version và phạm vi chạy lại riêng của nhóm.
