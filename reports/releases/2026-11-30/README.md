# Analysis và report release ngày 30 tháng 11 năm 2026

Mục tiêu là công bố code và kết quả có thể kiểm tra lại, giữ nguyên baseline
và private data. Các phần được commit riêng theo thứ tự:

1. Ba commit nền đã tạo ngày27/11: source-bound annotation contracts,
   language-specific main execution, approved frozen v2 source pin.
2. Diagnostic prompt/budget cho Gemma và Qwen, configs/prompts và tests.
3. Paired scoring, image-cluster CI, report-assets builder, helper restore
   frozen inputs và public aggregate-only figure replay.
4. Aggregate A/B metrics,24CIs,6CSV,5figures và source/audit receipts.
5. Word public, hướng dẫn tái lập, README/current context và release checks.

**Validation thực chạy trước push:**632CPUtests passed;5figures tái tạo từ
32aggregate rows/24savedCIs,0modelcalls/0bootstrapreruns. Word public27trang
đã render/kiểm, chỉ có1aggregateCIplot;4datasetphotos và per-sample raw
sections đã được loại khỏi cảpackageDOCX. [Verification](verification.json),
[JUnit](cpu_tests.xml). Đây không phải main inference hoặc humanQA mới.

**Đọc kết quả:** [Wordpublic](../../research_summary/Tong_hop_nghien_cuu_VLM_EN_VI_public_v1.docx),
[bảng/figures](../../stage1/v34/v2/index.html),
[Results/Discussion](../../stage1/v34/RESULTS_AND_DISCUSSION.md),
[reproduction guide](../../../docs/research/PUBLIC_ANALYSIS_RELEASE_V1.md).

A là primary8tokens;B post-hoc instruction+32tokens. ImageOptionB cốđịnh
trong cảhai. CIchoVI−EN, khôngB−A/model-effectCI. FPRkhôngđứngriêng,
MAE/disagreement cầncoverage; cácΔFPRCIs chứa0khôngchứngminhequivalence.
M1/M2DONE;M3giữcaveatGemmasmoke13/16valid. Không đổi GT/review/freeze.

Không công bố dataset photos, raw model predictions, casebookHTML, private
master/resultZIPs, modelweights, tokens hoặc môi trườnglocal. PublicCSV chỉ
có rows tổnghợp. Word đầy đủ và các input tái phân tích được chia sẻ riêng.

Trạng thái remote được xác minh sau các lượt push, ghi vào push receipt;
verification phía trên là bằng chứng trước push, không tự suy publish thành công.


## Xác minh công bố ngày 01 tháng 12

Đã push bảy commits và xác minh payload trên `origin/main` tại
`2b03b92675f2d81762644a8d98d2f77a0d107720`. [Push receipt](push_receipt.json)
ghi từng commit/message và các boundaries. Các kiểm thử632passed thuộc
lượt30/11, không được ghi thành test mới khi resume01/12.
