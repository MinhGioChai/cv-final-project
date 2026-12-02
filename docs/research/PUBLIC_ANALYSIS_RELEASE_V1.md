# Public analysis release ngày 30 tháng 11 năm 2026

**Cập nhật02/12:** xem [release mới](../../reports/releases/2026-12-02/README.md)
cho CPU extensions, full text-only2.880cells,48CIs và hai Word supplements.
B là trọng tâm trình bày nhưng vẫn post-hoc; A giữ primary frozen. Hướng dẫn
bên dưới giữ phạm vi đợt công bố30/11;24CI cũ không bị thay thế hoặc ghi đè.

Release gồm các commit riêng cho source prerequisites/freeze v2, diagnostic
helpers, analysis/CI, bảng/hình tổng hợp và Word public. Không dùng `git add .`
trên worktree nghiên cứu đang có WIP. Main config/GT/QA/raw không bị sửa bởi
việc công bố này; ba commit pin source đã được tạo từ 27/11 được giữ nguyên.

## Tái lập từ clone public

- CPU unit tests và các guards về parsing, paired missing/invalid, clustering,
  checkpoint compatibility, format diagnostic và aggregate validation.
- Năm figures PNG/SVG/PDF từ sáu CSV công khai, không cần ảnh hoặc VLM.
- Đọc Word public, Results/Discussion, 24 CI và provenance/source hashes.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[dev]" -r requirements-report.txt
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/render_public_figures.py --output exports/public_figures_replay_v1
```

Public tables ở `reports/stage1/v34/v2/tables/`, gồm task_language_metrics,
paired_en_vi,condition_changes,paired_ci,binary_response_bias,tallyqa_120_117.
Chúng chỉ có aggregate rows, không sample-level model outputs.
`render_public_figures.py` kiểm key/denominator/coverage/CI point trước vẽ lại;
không tính lại accuracy hoặc bootstrap từ một nguồn prediction giả.

## Phân tích từ raw cần private inputs

`analyze_conditions.py`, `analyze_gemma_format_check.py`,
`compute_condition_ci.py` và `build_report_assets.py` giữ implementation đã
chạy. Không sửa hash-bound runners để làm cho một clone thiếu inputs trông
như đã tái lập đầy đủ. Các file cần nhận riêng gồm:

1. Approved main manifest, review/revision proofs, pilot exclusions và 783 ảnh.
2. Năm nguồn raw cùng metadata/summary đã bind SHA: Qwen A EN/VI, Gemma A,
   Gemma B và Qwen B full. Gemma B bỏ 16 baseline_replication; Qwen B smoke không ghép full.
3. Saved analysis exports/CI và package evidence theo
   `reports/stage1/v34/v2/provenance.json`. Private Qwen B result ZIP có manifest
   checksum được CI runner kiểm; public `results_package.json` chỉ là receipt.
4. Một standalone frozen clone ở `exports/qwen_en_runtime_v2`, HEAD 01ccfed…,
   với các bound inputs đúng receipt. Không chép source cũ trong master đè code v2.

Sau khi nhận đúng private master và Qwen EN metadata, có thể khôi phục bound
inputs của frozen clone bằng helper đã giữ nguyên bytes:

```powershell
git clone . exports/qwen_en_runtime_v2
git -C exports/qwen_en_runtime_v2 checkout --detach 01ccfed75bf71764c6ddd0f727c5f145fdd4946c
.venv/Scripts/python.exe scripts/restore_frozen_inputs.py --root exports/qwen_en_runtime_v2 --master exports/VLM_ENVI_Main_Inference_Team_v1.zip --metadata results/main/local/tv1_qwen_en_main_v2/qwen_en.meta.json
```

Helper chỉ phục hồi inputs đã approved, không tạo QA hoặc gọi model.
Nó không phục hồi toàn bộ private results vào project root; chủ bộ dữ liệu
cần cung cấp đúng các paths còn lại trong provenance. Không chạy commands
phân tích raw cho tới khi đủ inputs; thiếu file/hash mismatch phải dừng.

Để replay CI/report assets, dùng version mới và giữ outputs cũ:

```powershell
.venv/Scripts/python.exe -X utf8 scripts/compute_condition_ci.py --version v2
.venv/Scripts/python.exe -X utf8 scripts/build_report_assets.py --version v3
```

Các lệnh trên chỉ CPU, nhưng cần dependencies của project và exact private
inputs. Không gọi lại VLM để đọc kết quả hoặc hoàn thiện report.

## Đọc kết quả và các giới hạn

A là primary 8 tokens. B là post-hoc stronger instruction +32 tokens, không
thay A. Cùng image preprocessing Option B trong cả hai conditions. Accuracy
all-expected tính invalid là không đúng; MAE/disagreement phải kèm coverage.
Mọi ΔFPR CI chứa 0 không chứng minh equivalence. CI cho VI−EN, chưa B−A hoặc
Qwen−Gemma. Tally sensitivity 117 giữ 5 label-corrected và loại 3 rewritten QA.

Main M1/M2 đã đạt; historical M3 Gemma smoke 13/16 valid không được tự đổi.
Models/hardware/trace khác nhau khiến latency/VRAM không phải controlled
cross-model comparison. Source Gemma A từ master ZIP có fingerprints nhưng
không có code commit/dirty metadata; giữ limitation đó.

## Word và casebook

[Word public](../../reports/research_summary/Tong_hop_nghien_cuu_VLM_EN_VI_public_v1.docx)
giữ phương pháp, kết quả, exact prompts và source references. Bốn dataset
photos cùng các per-sample raw case sections đã bị loại khỏi package DOCX,
kể cả orphan image relationships. Chỉ giữ một biểu đồ CI tổng hợp.

Bản đầy đủ `exports/Tong_hop_nghien_cuu_VLM_EN_VI_v1.docx`, casebook và các
privateZIPs không có trong Git. Việc tải repo không cấp quyền phân phối lại
ảnh dataset. Không đưa HuggingFace tokens hoặc checkpoint weights vào repo.
