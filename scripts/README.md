# Các nhóm script

`package_results_handoff.py` gói riêng các raw results được yêu cầu cùng
metadata/saved analyses vào ZIP ignored trong exports/, không gọi GPU và không
ghi đè ZIP cũ. Nhận/gửi ZIP qua kênh nội bộ; không push JSONL lên publicGitHub.
[Đường dẫn, checksum và cách giải nén](../docs/research/RESULTS_HANDOFF_V1.md).

`analyze_extensions.py` phân tích 8.000 outputs đã lưu bằng final adjudicated
manifest; `render_extension_figures.py` vẽ ba biểu đồ từ các bảng này.
[Lệnh, mẫu số và giới hạn](../docs/research/ANALYSIS_EXTENSIONS_V1.md).
`run_text_only_diagnostic.py plan` và `processor-probe` chỉ chuẩn bị trên CPU;
`run` cần phê duyệt GPU riêng gắn với plan hash, không tự chạy khi plan.
[Scope, smoke kỹ thuật và resume](../docs/research/TEXT_ONLY_DIAGNOSTIC_V1.md).
`compute_text_only_ci.py` tính riêng CI từ full text-only và saved image B:
48 contrasts, paired image-cluster bootstrap5.000/seed42, không gọi model.
Giữ bốn predictions trên mỗi mẫu và mọi câu hỏi trong ảnh. Chỉ bốn I_BA có
thêm Bonferroni98.75%; không suy rộng sang prompt mới hoặc cơ chế vision encoder.
[Bảng, phương pháp và lệnh tái lập](../reports/stage1/v44/completion.md).
`build_research_report_v3.py` giữ bản IEEE v2 và tạo Word v3 từ saved analyses;
dùng Python có python-docx rồi render/kiểm từng trang trước khi chia sẻ.

`build_report_assets.py --version v3` tạo bảng/biểu đồ và casebook từ các
outputs/CI đã verify; CPU-only, không gọi model. Bản dùng cho report hiện là
[v34/v2](../reports/stage1/v34/v2/index.html); xem
[nguồn, dependency và lệnh](../docs/research/REPORT_ASSETS_V1.md).
Luôn chọn output version mới khi replay; casebook có ảnh/raw ở `results/`,
chỉ chia sẻ nội bộ.

Team Phase A: `team_assignment.py plan --assignment configs/team_assignments_v1/TV1.yaml`
kiểm assignment 1.000 cells; không triển khai --language/core inference thay TV1.
`main_team_bundle.py` verify/restore private assets; `build_main_team_handoff.py`
tạo một master và bốn member ZIP nhỏ, dùng một source chung. [Phân công/PR](../docs/team_inference_v1/START_HERE.md).

| Vị trí | Dùng cho |
|---|---|
| `scripts/` | Pilot/setup, review, verify, nhận/gói dữ liệu và kiểm repository |
| `scripts/data/` | Acquisition, selection, materialize và VI drafts; không cần chạy lại để review |
| `scripts/legacy/` | Chỉ có local, ngoài Git: builders Word v1 theo scope cũ, không dùng tạo report V3 |

Lệnh và thứ tự thao tác tại [hướng dẫn nhóm](../HUONG_DAN_NHOM.md).
`run_main.py` mặc định CPU plan; dry-run bốn task không gọi model. Main execution
có QA/freeze gates; xem [baseline v1](../docs/research/BASELINE_V1.md).
Default candidate là `baseline_v3_option_b_v1.yaml`: RGB kích thước nguồn,
không thumbnail trước processor. `--smoke-per-task 1` chuẩn bị bound16cells
đủ hai model/bốn task/ENVI, vẫn qua toàn bộ gates. [Policy/M3](../docs/research/MAIN_OPTION_B_V1.md).
**27/11:** finalconfig được phê duyệt ở `configs/baseline_v3_final_v1.yaml`.
Dùng `--config` này cho finalplanning; CLI default Bdraft lịch sử vẫn giữ.
Đã chạy thật Qwen `--smoke-per-task 2`:16cells chỉQwen,16valid. Đây là
2mẫu/tácvụ×4task×2languages; Gemma và fullmain chưa được chạy tiếp.
[Lệnh thực tế và evidence](../reports/stage1/v23/completion.md).
`validate_image_ab.py` phục vụ technical pilot trước freeze với hardware,
plan/run/analyze riêng; mode mặc định full vẫn cần 30 ảnh/bốn task/QA/provenance/
exclusions. Mode mới `--mode repope-diagnostic --size 6` chỉ nhận canonical
pilot RePOPE đã approved; `--size 30 --phase1 <parent>` mở rộng bằng reuse
tương thích sau Phase1 đủ hai model. Không hoàn thành M3 hoặc mở main.
Xem [diagnostic GPU thật và lệnh](../reports/validation/repope_image_ab_v1/report.md);
[full validation v1](../reports/validation/image_ab_v1/report.md) giữ lịch sử.
`review_main.py` mặc định v2: export/import/bundle cho A/B mỗi người kiểm dịch
và ảnh/nhãn; dùng `--version v1` khi tái lập workflow cũ.
`aggregate_reviews.py` tổng hợp đủ submissions trong `reviewed_final` với Pet
đã duyệt, giữ các mẫu pending/rejected và xuất danh sách cần xử lý. Không sửa
nhãn nguồn hoặc tự freeze. [Lệnh và kết quả v16](../reports/stage1/v16/completion.md).
`adjudicate_reviews.py export` tạo HTML offline sửa VI/chốt nhãn cho28mẫu;
`validate --review ...` kiểm JSON trả về, chưa import/freeze main.
[HTML và hướng dẫn](../reports/stage1/v17/completion.md).
`revise_tallyqa.py` stage/export/validate đúng ba custom QA của nhóm, lưu
annotation gốc và yêu cầu hai confirmation gắn với final revision; không freeze.
`evaluate_tallyqa_sensitivity.py` lập mask120/117 hoặc chấm cùng raw predictions
thật bằng evaluator hiện có, không gọi GPU. [Lệnh V2 và QA còn thiếu](../docs/research/TALLYQA_CUSTOM_REVISIONS_V1.md).
`import_adjudications.py` stage25resolutions vào overlay mới, giữ source/history
và hai reviewer gate; export20mẫu cần B hoặc nhậnJSONBqua backendv2 hiện có.
[Lệnh và provenance](../docs/research/ADJUDICATION_IMPORT_V1.md).
Riêng Pet từ25/11 dùng `review_pet.py`: record declaration thật hoặc import
JSON `pet_source_review_v1`; không tạo reviewer B. [Policy/lệnh Pet](../docs/research/PET_SOURCE_REVIEW_V1.md).
Pilot dùng `run_pilot.py`; các alias cũ vẫn còn. Script data luôn chạy từ
project root, ví dụ `python scripts/data/prepare_main_selection.py --help`.
Lịch sử di chuyển script nằm trong báo cáo maintenance; dữ liệu/config paths giữ nguyên.
