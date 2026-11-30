# Dùng bảng, biểu đồ và casebook cho report

Bộ hiện tại: [mục lục](../../reports/stage1/v34/v2/index.html),
[kết quả/Discussion](../../reports/stage1/v34/RESULTS_AND_DISCUSSION.md),
[completion](../../reports/stage1/v34/completion.md).

Các file CSV là research exports full precision, đọc cùng mẫu số/coverage;
PNG dùng chèn nhanh, SVG/PDF giữ nét khi đưa vào Word/slide. Captions có trong
`reports/stage1/v34/v2/figures/captions.json` và dưới từng hình trong HTML.
Figures 01/03/04 là point estimates; chỉ figures 02/05 có CI đã được tính
ở stage v33. Không tự thêm error bar cho từng accuracy hoặc B−A.

Casebook `results/report_assets/v2/index.html` có 21 ảnh với 168 outputs,
nhúng preview để đọc offline. Bấm ảnh mở file gốc trên máy hiện tại; đường
dẫn gốc có thể không tồn tại khi chuyển máy, nhưng preview vẫn hiển thị.
Các preview không phải model input. `cases.json` và `selection_audit.json`
lưu provenance và các tiêu chí không có mẫu. `case_notes.md` là gợi ý phân
tích của assistant, chưa phải human adjudication. Không có nút đổi QA/GT.

Casebook và ZIP tổng hợp chứa ảnh/raw: giữ nội bộ. Aggregate tables/figures
ở reports được tách riêng để review trước khi đưa lên Git. Phiên này chưa
commit/push. Không cần chạy lại model hoặc CI để mở các artifacts đã có.

## Tái lập bằng CPU

Cần private approved manifest, ảnh và raw evidence đúng SHA như
`reports/stage1/v34/v2/provenance.json`, các exports v32/v33 và frozen source
clone `exports/qwen_en_runtime_v2`. Builder xác minh toàn bộ 8.000 cells,
reparse bằng parser frozen và kiểm checksum đầu vào trước/sau.

```powershell
.venv-infer/Scripts/python.exe -m pip install -r requirements-report.txt
.venv-infer/Scripts/python.exe -X utf8 scripts/build_report_assets.py --version v3
.venv-infer/Scripts/python.exe -m pytest tests/test_report_assets.py tests/test_condition_ci.py tests/test_statistics.py -q
```

Chọn version mới để giữ v1/v2; không overwrite output cũ. Builder chỉ đọc
inputs, tạo sáu CSV, năm figures × PNG/SVG/PDF, HTML và provenance. Không
load model, tính lại bootstrap, đổi main config/manifest/reviews/receipts.
Thư viện rendering được ghi trong provenance; không đổi dependency inference.

SHA outputs nằm ở `artifact_checksums.json`, riêng manifest ZIP bao trùm
cả ghi chú và tài liệu completion được thêm sau bước rendering.
