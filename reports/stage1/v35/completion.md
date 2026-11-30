# Word tổng hợp tiến trình dữ liệu phương pháp và kết quả

Ngày 30/11/2026 (Asia/Saigon), theo yêu cầu tạo Word làm nền để viết report.
Đã tạo `exports/Tong_hop_nghien_cuu_VLM_EN_VI_v1.docx`:
**27 trang, 24 bảng, 1 biểu đồ và 4 ảnh case**, tiếng Việt.

## Nội dung bàn giao

- Vấn đề/RQ/phạm vi V3, phản hồi giảng viên và giới hạn đóng góp.
- Tiến trình từ Stage0 ngày09/11 đến kết quả/CI ngày30/11.
- Nguồn/sampling1.000mẫu/783ảnh, translation, sequential A/B QA, Pet source-label
  exception, adjudication13corrected labels và3same-image custom TallyQA.
- Image audit813ảnh và RePOPE-only GPU diagnostic240measured cells;
  phân biệt preprocessing OptionB với output ConditionB.
- Checkpoint/revision/NF4/FP16-BF16/processor/decoding, parser và công thức metrics.
- Ledger8.000experimental cells, primaryA/diagnosticB, coverage/invalid,
  FPR/FNR/Yes rate, paired outcomes, A→B transitions,24CIs và Tally120/117.
- Bốn qualitative cases có ảnh/raw, caveats, gates và provenance/recovery.
- Discussion/limitations, hướng viết report,16exact prompt templates,
 20 nhóm nguồn trong repo và các hashes/lệnh tái phân tích CPU.

Không có literature review mới; không claim novelty đã được xác nhận,
human review mới cho cases, report nộp hoặc slides đã xong. M1/M2 giữDONE;
M3historicalGemma smoke13/16valid giữ caveat. Word có ảnh/rawexcerpts,
giữ nội bộ trong exports, không commit/push.

## Kiểm tra đã thực hiện

[Verification](verification.json): 32mainaccuracy values,24CIentries và16template
prompts khớp nguồn đã lưu; ba QA revision cuối khớp registry. Đối chiếu950file
được stagev34 bảo vệ cùng các input nguồn authoring, tất cả giữSHA.
DOCX có24tables/repeatingheaders,26explicitpagebreaks/27pages,5inlineimages.

Authoring dùng python-docx của managed runtime. Canonical `render_docx.py`
đã thử nhưng thiếu `soffice.exe`; runtime manifest không bundleLibreOffice.
Dùng MicrosoftWord trong COM instance riêng, ẩn, read-only, exportPDF;
rasterize bằng Poppler của managed runtime ở120dpi. Đã xem đủ27trang PNG,
sửa mục lục/khoảng trắng và vẽ lại cùng16CIcoordinates với cỡ chữ dễ đọc
khi chènWord. Final27pages được kiểm; các trang không đổi giữa render
được đối chiếu PNGchecksum với bản đã xem. Không dùng desktopLibreOffice.

**0modelcalls,0bootstrapruns; không chạy lại unit suite.** 22tests của v34
là lịch sử, được ghi rõ trongWord, không coi là test mới của phiên tạo tài liệu.
Không sửa parser/runtime/modelconfig/QA/GT/manifests/raw hoặc artifacts cũ.

## File và context

Mới: DOCX trongexports; builders/inputs/renderQA local trong
`reports/maintenance/2026-11-30/research_synthesis/`; completion/verificationv35.
Cập nhật README/reports index và completionv62. Journalv22–v61 giữbytes,
historyv1–v21 không sửa. [Context preservation](context_preservation.json).

Bước tiếp: nhóm dùngWord để viếtreport, đối chiếu primaryliterature,
đọc/chọn qualitativecases, rồi chuẩn bị slides/rehearsal trước03/12/2026.
