# Gemma EN–VI: kiểm tra kết quả nhận từ nhóm

Ngày 29/11/2026. Đây là audit CPU trên evidence GPU nhận được, không phải GPU run mới.
Raw/review/GT/config/parser/freeze được giữ nguyên. Không chạy lại Qwen hoặc Gemma.

## Kết quả xác minh

2.000/2.000 main cells duy nhất: EN 978 valid/22 invalid; VI 883 valid/117 invalid; 0 failed/missing/duplicate.
Strict schema/parser khớp toàn bộ 2.000 main +16 smoke records; mọi main logits trace ghi finite.

| Task | EN invalid | VI invalid | Số cặp cả hai valid |
|---|---:|---:|---:|
| object_existence | 0/600 | 0/600 | 600/600 |
| spatial | 0/120 | 0/120 | 120/120 |
| counting | 20/120 | 117/120 | 3/120 |
| fine_grained | 2/160 | 0/160 | 158/160 |

## Diễn giải và xử lý

TallyQA VI invalid97,5%; EN16,67%. Trong invalid counting, VI100/117 và EN20/20 đạt8 tokens mà không EOS; đây là evidence token-cap, không chỉ suy đoán từ câu bị cụt. VI17invalid còn lại vẫn sai format dù kết thúc trước/ở EOS.
Các câu có số trong lời giải vẫn invalid theo full-answer parser; parser chỉ làm sạch punctuation biên, không tìm số giữa câu. Không đồng nhất invalid với sai quan sát thị giác, cũng không khẳng định câu hỏi đều được hiểu đúng.
Baseline chính giữ nguyên strict parsing: accuracy trên toàn expected tính invalid là không đúng, invalid rate báo riêng. MAE/accuracy valid-only cần ghi denominator/coverage; TallyQA VI chỉ3valid, không đại diện120câu. Paired numeric disagreement chỉ có3/120cặp valid, không chuyển invalid thành số0/NO hay tính hai invalid là cùng một đáp án.
Không đổi prompt, max_new_tokens, parser hoặc retry invalid sau khi thấy outputs để thay baseline. Nếu nhóm muốn đọc nghĩa câu trả lời, lập sensitivity hậu nghiệm tách biệt, áp quy tắc đối xứng EN/VI và cả hai model, đánh dấu trường hợp không xác định/truncated, tuyệt đối không overwrite raw.

## Khả năng dùng chung với Qwen v2

Gemma chạy v1 protocol74353c78…; Qwen EN chạy v2 protocol37227b88…. Canonical protocol/run identity của Gemma tự nhất quán; toàn bộ recorded input hashes khớp file nguồn hiện có;19implementation fingerprints khớp private master v1.
Hai protocol cùng grid4.000, sample IDs/ảnh/GT, từng prompt text/hash, model/processor revisions và config, preprocessing B, decoding/max_new_tokens8. Settings khác đúng experiment_id/freeze_receipt; source khác đúng baseline_contract.py và baseline_runtime.py. Diff commit a490d38 đã kiểm: thêm chọn shard/metadata, không thay prepare-image/load/generate/parser.
Do đó không có căn cứ yêu cầu chạy lại Qwen EN chỉ để có cùng hash. Có thể đăng ký compatibility bridge cho phân tích nội dung khi giữ nguyên identity hai run và công khai khác biệt. Không relabel v1 thành v2 hoặc nạp chung checkpoint. Gemma không có Git commit/dirty state (chạy source từ master); fingerprints phù hợp nhưng không chứng thực độc lập source thực thi. GPU3070Ti8GB khác3060Laptop6GB, không so latency/VRAM như thí nghiệm hardware-controlled.

## Smoke, gates và giới hạn

Gemma smoke16recorded:13valid/3invalid,0failed,0boundedmissing. Field missing1984 trong summary là ngoài smoke, không phải1.984smoke bị thiếu. Có evidence loading/generation thật, nhưng không đánh dấu đạt all-valid smoke/M3.
M1giữ DONE; M2receipts v1/v2 giữ nguyên. M3 không tự đánh DONE. Gemma main đã nhận và kiểm tra, không cần thành viên khác chạy Gemma VI trùng lần nữa chỉ vì phân công cũ. Qwen VI vẫn cần xác minh kết quả.
Đã chạy: offline assertion/hash/provenance checks và2016schema/parser validations; không chạy lại589tests hoặc GPU. Giữ nguyên9files nhận được theo SHA256. Raw folder được thêm vào.gitignore để tránh public upload.

## Artifacts và tái lập

- Evidence có cấu trúc/metrics/provenance: `reports/stage1/v29/gemma_received_audit.json`.
- Script audit local: `reports/maintenance/2026-11-29/audit_received_gemma.py`; dùng pinned runtime clone tại `exports/qwen_en_runtime_v2`.
- Lệnh đã chạy: `.venv-infer/Scripts/python.exe -X utf8 reports/maintenance/2026-11-29/audit_received_gemma.py`.
- Script giữ report version hiện hữu; nếu tái lập cần dùng output version mới. Không download/load model.
- Main raw gốc: `TV3_gemma_en_vi_results_v1/tv3_gemma_main_v1/gemma.jsonl` (private).
- Source inference/config/prompts/reviews/dataset/freeze không sửa; không tự phê duyệt thí nghiệm phụ hoặc main mới.
