# Mục lục báo cáo và bằng chứng

**Results handoff02/12:** [gói raw nội bộ đã kiểm](stage1/v48/completion.md),
[cách nhận/giải nén](../docs/research/RESULTS_HANDOFF_V1.md),
[Qwen object-level rates](stage1/v39/tables/qwen_object_prompt.csv).

**Release02/12:** [kết quả mới và cách tái lập](releases/2026-12-02/README.md),
[text-only2.880cells](stage1/v41/completion.md), [48CI](stage1/v44/completion.md),
[Word kết quả6trang](research_summary/EN_VI_VLM_Text_Only_Results_Addendum_v1.docx),
[Word CI4trang](research_summary/EN_VI_VLM_Text_Only_CI_Report_v1.docx).

**Release30/11:** [Wordpublic27trang](research_summary/Tong_hop_nghien_cuu_VLM_EN_VI_public_v1.docx), [5figures/6CSV](stage1/v34/v2/index.html), [Results/Discussion](stage1/v34/RESULTS_AND_DISCUSSION.md), [reproductionguide](../docs/research/PUBLIC_ANALYSIS_RELEASE_V1.md). Các mốc bên dưới giữ trạng thái lịch sử; xem completion cho trạng thái mới.

| Cần xem | File hoặc thư mục |
|---|---|
| Trạng thái hiện tại và context qua phiên | [completion.md](completion.md) |
| Tổng hợp review 26/11:972 đạt,28 cần xử lý | [Stage1 v16](stage1/v16/completion.md), [JSON](stage1/v16/aggregation.json), [danh sách đối soát](stage1/v16/needs_resolution.csv) |
| HTML editor cho28mẫu chưa chốt | [Stage1 v17](stage1/v17/completion.md), [export receipt](stage1/v17/export.json); chưa có quyết định thật gửi lại |
| Pet QA theo nhãn nguồn, 160 mẫu đã import | [Stage1 v15](stage1/v15/completion.md); một xác nhận thật cho dịch/chất lượng ảnh, không phải hai người nhận diện giống |
| Main Option B đã được chọn | [Stage1 v14](stage1/v14/completion.md), [candidate plan](stage1/v14/candidate_plan.json); code/CPU checks đạt, chưa freeze/M3 |
| Full validation bốn task v1 | [Report lịch sử](validation/image_ab_v1/report.md), [GPU kernel check](validation/image_ab_v1/gpu_kernel_preflight.json); còn thiếu task coverage, độc lập diagnostic mới |
| RePOPE-only diagnostic mới | [Report](validation/repope_image_ab_v1/report.md), [metrics](validation/repope_image_ab_v1/metrics.json); 30 ảnh/240 cells GPU thật, độc lập full validation và M3 |
| Baseline metadata, runner main và CPU grid 4.000 cells | [Stage 1 v13](stage1/v13/completion.md), [plan](stage1/v13/draft_plan.json) |
| Một hướng dẫn để hiểu project/tham gia/push | [Hướng dẫn nhóm](../HUONG_DAN_NHOM.md) |
| Rerun pilot local/Colab/Kaggle hiện tại | [Stage 1 v11](stage1/v11/completion.md), [dry-runs](stage1/v11/dry_runs.json) |
| Lịch sử completion v1–v21, giữ nguyên | [completion_history.md](completion_history.md) |
| Công bố GitHub từng phần và kiểm chứng tái lập | [Release 21/11](releases/2026-11-21/README.md) |
| Raw/summary pilot nhỏ cho người không GPU | [Pilot outputs](pilot_outputs/README.md) |
| Review hiện hành: A/B mỗi người kiểm cả dịch và ảnh/nhãn | [Stage 1 v12](stage1/v12/completion.md), [ZIP receipt](stage1/v12/review_bundle.json) |
| Pilot human QA hoàn tất, main drafts/22 gói review v1 lịch sử | [Stage 1 v10](stage1/v10/completion.md), [readiness](stage1/v10/readiness.json), HTML nhận qua ZIP riêng |
| Selection 1000 và RePOPE draft tại v9 | [Stage 1 v9](stage1/v9/completion.md), [readiness lúc đó](stage1/v9/readiness.json) |
| QA packet/inventory tại v8 | [Stage 1 v8](stage1/v8/completion.md), HTML QA cũ giữ local, [sampling RePOPE](stage1/v8/repope_sampling_v1.json) |
| Audit theo handoff mới | [Audit V3 ngày 12/11](audits/2026-11-12/repository_audit_v3.md) |
| Gemma pilot NF4/BF16 hoàn tất | [Stage 1 v7](stage1/v7/completion.md), [evaluation](stage1/v7/gemma_bf16_evaluation.json), [statistics](stage1/v7/gemma_bf16_statistics.json) |
| Gemma FP16 output rỗng trước khi sửa | [Stage 1 v6](stage1/v6/completion.md), [evaluation](stage1/v6/gemma_fp16_evaluation.json) |
| Qwen pilot thật | [Stage 1 v4](stage1/v4/completion.md), [Qwen measurements](stage1/v4/qwen_local_report.json), [10 cases](stage1/v4/local_cases.md) |
| Evaluation và image-cluster CI | [Stage 1 v5](stage1/v5/completion.md), [metrics](stage1/v5/qwen_evaluation.json), [statistics](stage1/v5/qwen_statistics.json) |
| Source audit và classifier feedback | [Stage 1 v2](stage1/v2/completion.md) |
| Translation acceptance và portable dry runs | [Stage 1 v3](stage1/v3/completion.md) |
| Foundation/preflight ban đầu | [Stage 0](stage0/completion.md) |

Tests/dry runs không phải predictions thật; source audit không phải human
image QA; bản dịch approved không đồng nghĩa ảnh/nhãn approved. V3 chỉ đổi
scope/ưu tiên, không tự tạo kết quả mới.

Proposal/Word, maintenance reports, render/source snapshots và progress notes cũ
được giữ local trên máy gốc, ngoài bản Git. Các liên kết trong stage reports
lịch sử có thể trỏ đến artifacts local; không phải đầu vào bắt buộc để tái lập.
