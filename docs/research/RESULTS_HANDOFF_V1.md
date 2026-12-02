# Nhận results để tổng hợp report — 02/12/2026

Các file trong danh sách yêu cầu là output thô theo từng mẫu. Theo quyết định
nhóm, chúng được gửi riêng bằng ZIP, không push JSONL lên GitHub công khai.
GitHub giữ source, bảng/hình tổng hợp và các Word public. Không cần GPU để đọc
hoặc phân tích kết quả đã lưu.

## ZIP nội bộ

Chủ project gửi riêng file:
`exports/result_handoff_2026-12-02/EN_VI_VLM_Results_For_Analysis_v1.zip`.
Khoảng4,8MB, gồm52file nguồn giữ nguyên bytes và3file hướng dẫn/manifest/verifier.
Các đường dẫn raw trong ZIP:

- `results/main/local/tv1_qwen_en_main_v2/qwen_en.jsonl` —Qwen A EN.
- `results/main/local/tv2_qwen_vi_main_v2/qwen_vi.jsonl` —Qwen A VI.
- `results/diagnostics/qwen_condition_b_v1/full/qwen.jsonl` —Qwen B EN–VI.
- `results/diagnostics/gemma_format_check_v1/gemma.jsonl` —Gemma B và engineering replication riêng.
- `results/diagnostics/text_only_v1/full/` —Qwen/Gemma text-only EN–VI, gồm toàn bộ8file trong thư mục.

Kèm metadata, summary, text-only plan, saved analyses và hai bộ CI. Các file
Gemma A, ảnh, final manifest và weights không được gói vì người nhận đã có.
Manifest cuối phải có SHA256
`15a4e887599a43c22e5417a45fca0fd214b7af5c466c06f77d5e3cd9dd8a8400`.

## Giải nén và kiểm tra

1. Giải nén vào một thư mục tạm MỚI trước. ZIP không có thư mục project bao
   ngoài; trong đó đã có `results/`, `reports/` và file verifier.
2. Mở terminal tại thư mục vừa giải nén, chạy `python verify_results_handoff.py`.
3. Sau khi52file đạt checksum, chép nội dung `results/` và `reports/` vào root
   project, cạnh `pyproject.toml`. Không tạo thêm một cấp `results/results/`.
4. Nếu file đích đã tồn tại, so SHA256 với `RESULTS_HANDOFF_MANIFEST.json`.
   File giống nhau thì giữ; file khác nhau thì dừng và đối chiếu, không ghi đè
   kết quả hoặc cấu hình đang làm.

Các JSONL có8.896records:8.880scored cells trong gói và16baseline_replication
của Gemma. Kết hợp với2.000Gemma A người nhận đã có sẽ đủ10.880scored cells
thuộc image A/B và full text-only.

Đặc biệt Gemma B gồm16format_smoke+1.984format_full_remaining =2.000B cells.
Loại16baseline_replication khỏi B; không loại16format_smoke đã thuộc grid B.
32text-only engineering smoke không nằm trong gói/full totals. Không gộp các
run hoặc đếm lại repeated prompts thành một lần inference.

## Nguồn phân tích đã có

- Image A/B: đọc `results/analysis/conditions_ab_v1/latest.json`, sau đó
  `observed_cells.csv` ở directory được chỉ định. CSV này bao phủ cả8.000image cells.
- Text-only: `results/diagnostics/text_only_v1/analysis/` và `full/`.
- CIs: `results/analysis/condition_ci_v1/`, `results/analysis/text_only_ci_v1/`.
- CPU extensions: `results/analysis/extensions_v1/`, gồm bảng object/prompt
  của Qwen và excluding-person sensitivity đã tính từ trước.

Bảng [Qwen object-level metrics](../../reports/stage1/v39/tables/qwen_object_prompt.csv)
có288aggregate rows =72object groups×2conditions×2languages, với denominators,
FPR/FNR và paired counts. Đã đối chiếu tổng600mẫu/group model-condition-language
và FN với kết quả RePOPE. Đây là số đếm/descriptive rates đã có, không phải
kiểm định causal ảnh/cách hỏi hoặc CI subgroup mới.

Các mục chưa thực hiện như mismatched images, paraphrases hay factorial
instruction×token budget vẫn chưa được chạy. Không coi chúng là việc bắt buộc
phải bổ sung trong lần nhận results này.

Gói ZIP không thay QA/freeze gates và không tự cấp phê duyệt chạy GPU. Một số
legacy analysis scripts còn yêu cầu pinned runtime và private proofs đúnghash;
ZIP không được mô tả thành một bản clone đầy đủ mọi private input.

## Tạo lại ZIP nếu cần

`python scripts/package_results_handoff.py --output exports/result_handoff_replay_v2.zip`

Lệnh kiểm credential patterns, giữ nguyên source files, ghi checksum và từ chối
ghi đè ZIP đã có. Output phải nằm trong ignored `exports/`. Không thêm ZIP hoặc
raw JSONL vào Git. [Biên bản kiểm tra gói](../../reports/stage1/v48/completion.md).
