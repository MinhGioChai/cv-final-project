# Hoàn thành bộ bảng/biểu đồ và candidate failure cases

Ngày **30/11/2026 (Asia/Saigon)**. Hoàn tất phạm vi chuẩn bị report từ
outputs/CI đã có; chưa phải report cuối hoặc human interpretation được duyệt.

## Artifacts dùng ngay

- [Mục lục bảng và hình](v2/index.html): **6 CSV full precision**, **5 figures**,
  mỗi figure có PNG 200 dpi, SVG và PDF, kèm captions.
- [Results và Discussion](RESULTS_AND_DISCUSSION.md): bảng chính, diễn giải
  RQ1/RQ2, format/coverage, paired outcomes, CI, sensitivity117 và hạn chế.
- [Casebook nội bộ](../../../results/report_assets/v2/index.html): **21 mẫu /
  168 outputs thật**, có ảnh, EN/VI, GT, tám outputs, raw/parsed/status,
  prompts, image hash, source path/line/cell ID và protocol.
- [Ghi chú đọc case](../../../results/report_assets/v2/case_notes.md): ví dụ
  recovery/regression, format-valid nhưng sai, agreement nhưng sai; chỗ ảnh
  nhỏ/mơ hồ được ghi rõ. Đây là phân tích assistant, không phải human approval.
- [Hướng dẫn và lệnh CPU](../../../docs/research/REPORT_ASSETS_V1.md).
- Private ZIP chia sẻ nhóm: `exports/Report_Assets_EN_VI_v1_PRIVATE.zip`, có
  manifest SHA256; casebook nhúng ảnh để đọc offline. Không đưa ZIP lên public.

V2 là bản dùng cho report: dời nhãn số trong figure05 để tránh chồng lên CI.
V1 giữ nguyên để đối chiếu; CSV và `cases.json` v1/v2 giống byte-for-byte.
Snapshot builder v1 giữ local ở `development/`; source cuối là
`scripts/build_report_assets.py`. Không chọn lại cases sau khi xem ảnh.

## Nguồn và kiểm chứng thực chạy

Nguồn 8.000 cells: A 4.000 baseline chính + B 4.000 diagnostic hậu nghiệm.
Không tính smoke hoặc Gemma baseline_replication vào grid. CI dùng lại
stage v33: **không bootstrap lại và không model calls mới**.

Builder đối chiếu 8.000 exported cells với 5 raw JSONL (file/dòng/hash),
reparse bằng parser frozen, kiểm typed GT/image hash/prompt hash và source
cell/protocol IDs. Đối chiếu valid/correct counts của 32 task-language rows
với metrics đã có, kiểm CI point estimates khớp accuracy gaps.
**950 file đầu vào** được checksum trước/sau, gồm ảnh main, manifests,
review proofs, receipts, configs/prompts và raw/metadata/analysis sources;
không thay đổi file nào trong tập bảo vệ. [Provenance](v2/provenance.json).

Selection gồm 24 slots đã định nghĩa trong code, tie-break SHA256("42|ID"),
không reuse sample. Có 21 slots được điền: 7 RePOPE, 5 VSR, 6 TallyQA, 3 Pet.
Ba slot trống được giữ trong audit: Qwen A Pet EN-sai/VI-đúng và cả hai chiều
jointly-valid correctness mismatch của Gemma A TallyQA. Không bù bằng ví dụ
khác. Đây là purposeful qualitative sampling, không phải ước lượng tần suất.

Đã xem PNG của cả năm figures (figure05 đã sửa vị trí annotation), contact
sheet 21 ảnh và ảnh gốc của bốn cases được ghi trong notes. Chưa có human
review mới của casebook, chưa render/check HTML trong browser; HTML được
kiểm cấu trúc/link/ảnh nhúng bằng script. Không tuyên bố visual cause cho
mọi case hoặc tự sửa nhãn từ quan sát sau inference.

Tests thực chạy:

```powershell
.venv-infer/Scripts/python.exe -X utf8 -m pytest tests/test_report_assets.py tests/test_condition_ci.py tests/test_statistics.py -q --junitxml=reports/stage1/v34/tests.xml
```

**22 passed**, 0 failed; [JUnit](tests.xml). Bốn tests mới kiểm typed invalid,
không trích số trong câu, duplicate cells và selection giữ regression/empty
slots/determinism. Không mang số tests cũ sang làm evidence cho phiên này.
Matplotlib 3.10.8 được cài để render CPU; không sửa Torch/Transformers hoặc
inference precision/model config. Rendering versions ghi trong provenance.

## Kết luận được phép và giới hạn

- Tất cả ΔFPR CIs chứa0: không kết luận rõ khác biệt FPR, cũng không tuyên bố
  hai ngôn ngữ tương đương. Cần trình bày FNR/Yes rate cạnh FPR.
- Gemma A TallyQA VI 117/120 invalid; primary accuracy gap chịu ảnh hưởng
  format. MAE/paired disagreement cần coverage, không diễn giải n=3 như120.
- B có 4.000/4.000 valid nhưng không cải thiện mọi task; prompt và budget
  cùng đổi. Agreement tốt hơn không đủ cho correctness, đặc biệt Gemma VSR.
- CI chỉ cho VI−EN, pointwise; chưa có B−A/model-effect CIs hay multiplicity
  adjustment. Không dùng overlap CIs để suy các contrast chưa tính.
- Pet nhãn giống kế thừa nguồn theo policy đã duyệt, không fabricate expertise.

## Gates và công việc còn lại

**M1 DONE / M2 DONE**, không freeze mới. **M3 không tự đánh pass hồi tố**:
Gemma baseline smoke lịch sử13/16 valid. Đã có main outputs, giữ nguyên audit.
Hai pilot đã xong; không nhắc Gemma setup như pending. RQ3/RQ4 không mở.

Tiếp theo: nhóm đọc/select vài cases cho slide → viết report cuối và kiểm
literature/novelty → làm slides/rehearsal trước03/12 → review và publish
reproducibility artifacts theo từng commit. Không cần inference mới.

## File mới/cập nhật trong phạm vi phiên

Mới: `scripts/build_report_assets.py`, `tests/test_report_assets.py`,
`requirements-report.txt`, `docs/research/REPORT_ASSETS_V1.md`, stage v34,
derived casebook trong `results/report_assets/` và ZIP private trong exports.
Cập nhật: README, scripts/README, reports/README, reports/completion.
Giữ nguyên core parser/evaluate/statistics/runtime và mọi raw/frozen/QA.
Repo vẫn có WIP từ các phiên trước; phiên này không commit/push hoặc dọn WIP.

Reproduce figures/casebook với version mới:

```powershell
.venv-infer/Scripts/python.exe -m pip install -r requirements-report.txt
.venv-infer/Scripts/python.exe -X utf8 scripts/build_report_assets.py --version v3
```

Giữ v1/v2. Report/ghi chú là tài liệu diễn giải, không được tạo bằng model run.
Outputs có checksum ở `v2/artifact_checksums.json`; package/verification receipts
bổ sung cho các tài liệu được viết sau rendering.
