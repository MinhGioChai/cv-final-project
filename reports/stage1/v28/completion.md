# Stage 1 v28 Qwen EN GPU thực nghiệm local đã hoàn tất

Ngày 27/11/2026. Theo approval thật “oke, triển khai giúp mình” cho v2/pin mã/
8 EN smoke rồi 1.000 EN nếu smoke đạt, đã chạy **8/8 smoke valid** và
**1.000/1.000 main valid**, 0 invalid/failed/missing/duplicate trong final records.
Chỉ Qwen EN; không Qwen VI, Gemma hoặc full 4.000. Không sửa GT/prompts sau outputs.

## Kết quả EN mô tả

| Dataset | Valid | Correct | Accuracy all expected |
|---|---:|---:|---:|
| RePOPE | 600/600 | 548 | 91,33% |
| VSR | 120/120 | 94 | 78,33% |
| TallyQA | 120/120 | 97 | 80,83% |
| Oxford Pet | 160/160 | 135 | 84,38% |

RePOPE EN FPR 10/306 =3,27%; FNR 42/294 =14,29%; Yes Rate 262/600 =43,67%.
TallyQA MAE valid 0,3833; sensitivity 117 giữ năm labels sửa, loại ba QA viết lại:
95/117 correct. Per-category/per-class counts nằm trong metrics JSON.
Đây chưa phải paired comparison: **không có ΔFPR, EN–VI disagreement, paired
transitions hoặc CI** cho main vì VI chưa có. Chưa kết luận RQ1/RQ2 hoàn tất.

Latency processor/generate/decode p50 738.48 ms,
p95 1101.03 ms. Peak allocated 2849.53 MiB;
peak reserved 3666.00 MiB. Không coi là controlled
throughput benchmark; timing giữ cell đầu và run có interruption/reload.

## Mã freeze và môi trường

Prerequisite source commit `ffaf6d9b06e464b619059fc2f5e2ef14b32c4d4b` tách rõ phần
annotation đã làm từ trước; TV1 sharding `a490d38c7618719df0786605e2dac3d4be17bb45`.
Clean runtime release **`01ccfed75bf71764c6ddd0f727c5f145fdd4946c`**.
Protocol **`37227b8862f04b3ec050e47472de679bf38ec7a6751c61edc81ed08c0e01d546`**.
Config `configs/baseline_v3_team_final_v2.yaml`; receipt `data/freezes/main_team_v2.json`;
user authorization thật và release record được pin cùng code. Các commit này
hiện local; không claim đã push/PR/merge thành common cloud release.

Inference chạy từ standalone clone sạch `exports/qwen_en_runtime_v2`, code_dirty=false;
19 implementation files và entrypoint khớp exact SHA commit. RTX 3060 Laptop
6 GB, NF4/FP16, revision `66285546d2b821cf421d4f5eb2576359d3770cd3`, eager,
greedy, batch1/max_new_tokens8, offline đúng pinned cache. Option B: source RGB
giữ W×H trước pinned processor. Cả 1.000 records giữ source dimensions đúng.
Original 783 ảnh, 65 bound nonimage inputs, review/GT/exclusions, v1 receipt/raw,
master/bốn ZIP và history cũ giữ nguyên bytes; WIP root không reset hoặc clean.

## Sự cố ghi checkpoint và resume minh bạch

Run đầu dừng vì Windows PermissionError tại os.replace checkpoint, sau **644
saved valid records**. Lưu nguyên raw/meta/console/receipt trước recovery. Lỗi
tái hiện cả trong/ngoài sandbox và cả khi không có reader; reader-only fixes
chưa đủ. Không sửa 19 frozen inference files, model, precision hoặc protocol.

Chạy missing-only resume **356 generation calls đo được**, giữ nguyên prefix
644 records byte-for-byte, không --retry-failed hoặc chọn prediction tốt hơn.
Tắt live checkpoint readers. Outer storage guard có SHA riêng, chỉ thử lưu đúng
validated bytes nếu pinned CLI save lỗi; không monkeypatch hàm inference.
Synthetic 100 saves với bounded IO retry đạt. Trong resume thực tế, guard có
**0 storage-recovery events**; core chạy đến cuối và save thành công.

Một attempt trước lỗi save đầu tiên không được lưu; không còn output/trạng thái
GPU để phục hồi. Vì vậy **1.008 saved GPU outputs** (1.000 main +8 smoke) là đã
biết; **1.009 chỉ là upper bound/code-path inference**, không phải counter GPU đo
trực tiếp. `generation_calls_this_invocation=356` trong final summary là số của
lần resume cuối; `total_attempts_in_file=1000` là dataset raw cuối. Giữ receipt
count inference ban đầu riêng cùng correction, không che sự cố.

## Kiểm chứng và bàn giao

- Strict schema/parser và cell/prompt/source/GT/model/code/protocol identity:
  1.000 predictions, 1.000 unique expected EN cells, không trộn smoke/VI.
- Backup root khớp raw/meta/summary của clean clone; prefix644 và ảnh783 nguyên SHA.
- Smoke/main trùng tám cells: **0 parsed flips / 0 raw text changes**, chỉ là
  engineering check trên outputs đã có, không thêm RQ hoặc generation.
- Đã clone code bundle và restore từ master riêng vào clone khác: 12 metadata
  files +785 assets, protocol đúng/Git clean, 0 model calls.
- 589 CPU tests ở v27 là run trước pin; không tính lại thành một lượt test mới
  trong stage GPU. Storage diagnostics và real GPU outputs được ghi riêng.

Raw/CSV/metrics private ở `results/main/local/tv1_qwen_en_main_v2/`;
smoke riêng `results/main/local/tv1_qwen_en_smoke_v2/`.
Private handoff **`exports/TV1_Qwen_EN_results_v2.zip`**, 2.76 MiB,
SHA256 `bdbb2e56d98beff822eda4ccac00d479b169f68f80e64ff22f0f5b0f52bb35c3`; có raw/meta/summary/CSV/protocol/logs/code bundle/
restore helper, **không weights hoặc ảnh**. Không push raw hoặc ZIP này lên public GitHub.

Links: [EN report](results_en_only.md), [metrics](metrics_en_only.json),
[integrity](raw_integrity.json), [final verification](final_verification.json),
[package receipt](results_package.json), [recovery](checkpoint_monitor_recovery.json),
[guard call counts](guarded_resume_calls.json), [reproduction origins](reproduction_inputs.json).

## Gates và bước tiếp

**M1 DONE, M2 v2 DONE, Qwen EN smoke/main DONE.** Global M3/paired main còn
Qwen VI và Gemma. Ba shard khác cần cùng frozen inference semantics/code và
authorization phù hợp; cloud setup/native BF16/collection vẫn phải kiểm thật.
Không dùng old master source v1 thay pinned runtime v2 hoặc sửa frozen code giữa
các shard. Còn 3.000 expected cells chưa chạy trong full 4.000 grid; đây là 25%
cells của main grid, không phải 25% toàn bộ project. Ưu tiên TV4 collection và
Qwen VI/Gemma smoke/inference rồi paired evaluation/report; không RQ3/RQ4/training.
Không chạy lại Qwen EN đã hoàn tất khi resume phiên sau.
