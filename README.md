# Benchmark VLM Anh Việt

**03/12 — Report thay đổi và prompt A–B:**
[Word26trang, đủ17ảnh](reports/research_summary/Danh_sach_17_anh_va_QA_thay_doi_v2.docx),
[exact templates và ghi chú phương pháp](docs/research/REPORT_CHANGES_V2.md).
Word này được công bố theo yêu cầu cụ thể của nhóm; rawJSONL/ZIP kết quả vẫn
giữ nội bộ. File AGENTS.md được gỡ khỏi Git, bản local được giữ lại.

**Cần raw results để phân tích?** Nhận ZIP nội bộ theo
[hướng dẫn results handoff](docs/research/RESULTS_HANDOFF_V1.md).
Các JSONL không được push lên GitHub public. Bổ sung
[Qwen object-level FPR/FNR](reports/stage1/v39/tables/qwen_object_prompt.csv)
để đọc số liệu theo loại vật mà không cần raw.

**02/12: Đã bổ sung phân tích text-only và 48 confidence intervals.**
[Kết quả thật 2.880 cells](reports/stage1/v41/completion.md),
[CI và phương pháp](reports/stage1/v44/completion.md),
[CPU subgroups/sensitivity](reports/stage1/v39/index.html).
Condition B là trọng tâm trình bày, vẫn là post-hoc; A giữ primary frozen.
[Mạch 15 phút và số liệu B](reports/stage1/v46/completion.md).

**Word bổ sung để nhóm ghép report:**
[Kết quả text-only, 6 trang](reports/research_summary/EN_VI_VLM_Text_Only_Results_Addendum_v1.docx)
và [48 CI, 4 trang](reports/research_summary/EN_VI_VLM_Text_Only_CI_Report_v1.docx).
Hai file chỉ chứa kết quả tổng hợp. Bản IEEE v3 đầy đủ có ảnh/raw vẫn được
chia sẻ riêng; ba Word local chưa được ghép thành một manuscript cuối.
[Cách tái lập và phạm vi bản công bố](reports/releases/2026-12-02/README.md).
Codex handoff đã gỡ khỏi cây Git hiện tại, bản sao giữ trên máy.

Zero-shot paired EN–VI evaluation của Qwen2.5-VL-3B-Instruct và Gemma 3 4B IT:
giữ cùng ảnh, ý nghĩa câu hỏi và GT, thay ngôn ngữ câu hỏi để đo hallucination,
hiệu năng và độ nhất quán. Không training/fine-tuning.

## Kết quả và tài liệu hiện tại

- Main QA: **1.000 mẫu /783 ảnh**, RePOPE600, VSR120, TallyQA120, Pet160.
- **8.000 experimental cells**: A4.000 primary +B4.000 post-hoc, tách smoke/replication.
  A3.854valid/146invalid; B4.000valid; cả hai0failed/missing.
- A dùng instruction gốc/8tokens. B đổi instruction và budget32tokens cùng lúc;
  không thay primary, không tách được tác động riêng của hai yếu tố.
- Cả hai dùng preprocessing OptionB: RGB kích thước nguồn → pinned processor.
  Chữ B trong preprocessing khác ConditionB về prompt/budget.
- 24 paired image-cluster CI95%,5.000resamples/seed42, hướng VI−EN.
  Pointwise, chưa multiplicity adjustment/equivalence test; chưa B−A/model-effect CIs.
- Full text-only:2.880/2.880valid,0failed/missing, không gộp32smoke. Thêm48CIs
  theo source-image clusters; chỉ bốn I_BA có Bonferroni98.75% bounds.
  Không suy CI chứa0 thành equivalence hoặc kết luận cơ chế vision encoder.
- M1/M2 DONE. M3 giữ caveat lịch sử: Gemma baseline smoke13/16valid;
  không đánh pass hồi tố dù đã nhận đủ main outputs. RQ3/RQ4 chưa triển khai.

**Bắt đầu đọc:**

1. [Word tổng hợp công khai](reports/research_summary/Tong_hop_nghien_cuu_VLM_EN_VI_public_v1.docx)
   — dữ liệu, phương pháp, tiến trình, kết quả, exact prompts và giới hạn.
2. [Năm biểu đồ và sáu bảng CSV](reports/stage1/v34/v2/index.html)
   — full precision; PNG/SVG/PDF. GitHub có thể hiển thị HTML dạng source;
   clone repo rồi mở file này bằng trình duyệt để xem mục lục.
3. [Results và Discussion](reports/stage1/v34/RESULTS_AND_DISCUSSION.md).
4. [Hướng dẫn tái lập và public/private inputs](docs/research/PUBLIC_ANALYSIS_RELEASE_V1.md).

Word tổng hợp public v1 ở trên không nhúng ảnh dataset hoặc raw answer theo mẫu;
Word minh họa17ảnh ngày03/12 là ngoại lệ được nhóm yêu cầu công bố riêng.
Bản đầy đủ và casebook21mẫu/168outputs được chia sẻ riêng trong nhóm.

## Tái tạo biểu đồ không cần GPU hoặc dữ liệu riêng tư

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[dev,analysis]" -r requirements-report.txt
.venv/Scripts/python.exe scripts/render_public_figures.py --output exports/public_figures_replay_v1
.venv/Scripts/python.exe -m pytest -q
```

Lệnh render dùng32aggregate rows và24CI đã tính, không inference hoặc bootstrap
lại. Chọn output path mới cho mỗi replay; CSV công khai không chứa prediction
theo sample. Các scripts tính lại từraw cần bộ inputs private đúng hash theo
[release guide](docs/research/PUBLIC_ANALYSIS_RELEASE_V1.md).

## Tham gia và nguồn thực nghiệm

[Hướng dẫn nhóm](HUONG_DAN_NHOM.md) giải thích setup/review/đóng góp;
[handoff thực nghiệm](hướng%20dẫn%20thực%20nghiệm/README.md) giữ lịch sử bàn giao.
Ưu tiên trạng thái mới trong [completion](reports/completion.md),
[protocol V3](docs/research/RESEARCH_PROTOCOL_V3.md) và
[hướng dẫn release](docs/research/PUBLIC_ANALYSIS_RELEASE_V1.md).
Các stage reports giữ trạng thái tại thời điểm tạo, không sửa thành lịch sử mới.

Code frozen v2 pin `01ccfed75bf71764c6ddd0f727c5f145fdd4946c`; các diagnostic
có hashes/scope riêng. Chạy mới cần đúng QA/freeze/authorization, không lấy
việc công bố code làm phê duyệt inference hoặc retry invalid.
Không đưa ảnh/raw/review HTML/masterZIP/weights/tokens lên public Git.
