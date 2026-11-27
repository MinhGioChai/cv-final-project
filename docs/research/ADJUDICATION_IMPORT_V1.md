# Nhập 25 quyết định adjudication — 26/11/2026

Người dùng cho phép tiếp tục tích hợp 25 quyết định còn lại sau khi ba QA
TallyQA mới đã có hai xác nhận hợp lệ. Nguồn là JSON28mẫu nhận nguyên bytes,
không phải model outputs. Không thay ảnh, sampling frame, models, prompts
template, Option B, parser hoặc primary RQ1/CI. Không tự freeze/main inference.

## Trạng thái hiện tại

Đã áp dụng đủ25quyết định vào candidate riêng:

- `data/main/adjudicated_v1/main_reviewed.csv`
- `configs/baseline_v3_adjudicated_v1.yaml`
- Registry/provenance: `data/reviews/main_adjudication_import_v1/registry.json`

Trong đó13nhãn thay (8RePOPE,5TallyQA),1VI thay; EN giữ nguyên.975rowngoài
nhóm25 không đổi, gồm cả ba customQA đã duyệt, VSR và Pet. Source CSV/JSON/
annotations, ảnh/SHA, original row và lịch sử A/B được giữ, không ghi đè.
13nhãn mới ghi `annotation_origin=human_label_corrected`, ground-truth source
trỏ về review SHA/ID, không giả thành official annotations. Mọi25row chứa
`adjudication_import.original_row` và nguyên decision/history của người chốt.

**Cập nhật27/11: Main1.000/1.000đủ hai gate.** Followup20 củaNguyễn Đăng Minh
đã nhận,19mẫu approved đủ ngay; trạng thái imageQA cuối được bổ sung theo
xác nhận rõ của người dùng rằng reviewer quên chọn approve. JSON gốc/pending
history và declaration giữ nguyên, không backdate hoặc giả phiên xem ảnh mới.
M1DONE/M2PENDING/M3NOT_RUN. Candidate `configs/baseline_v3_reviewed_v1.yaml`.
[Evidence](../../reports/stage1/v22/completion.md), [cấu hình trước freeze](../../reports/stage1/v22/freeze_review.md).

## Tại sao không tự approved cả25?

Một quyết định resolved có hai ô đã kiểm trong JSON là xác nhận thật của
người chốt **Khôi** cho câu VI/count cuối. Importer biểu diễn lại xác nhận
đó ở lượt A, giữ chính ID và thời điểm đã ghi; không tạo người/timestamp mới.
Original A/B vẫn còn nguyên trong original row, không sửa rejected→approved.

Đối với5mẫu, câu VI/GT không đổi và có một người khác đã approved cả dịch lẫn
ảnh/nhãn trên đúng nội dung đó. Importer tái sử dụng nguyên lượt thật này
làm xác nhận thứ hai; không cần họ duyệt lại.5ID là:

`repope_12dc10e9c0b0ad9d`, `repope_21557d7fa635be2c`, `repope_91dda65bc56a75ca`,
`tallyqa_5a8aa14b00e2852c`, `tallyqa_795eee81560d5215`.

Tại thời điểmv21,20mẫu khác chưa có hai người approved nội dung cuối. Một observation trùng
đáp án trong lượt rejected, góp ý trong history, hoặc cùng IDKhôi ở lượt
cũ và mới đều không được đếm thành người thứ hai. Giữ yêu cầu hai ID thật;
nhập annotation không đồng nghĩa đóng QA hoặc freeze gate.

## Workflow20mẫu đã hoàn tất — giữ để truy vết, không cần làm lại

Các bước dưới đây là workflow đã dùng. Mọi20mẫu đã đủ xác nhận; phần việc
tiếp theo là nhóm xem final manifest/config/prompts để quyết định M2.

Mở **`exports/main_final_20_confirmation_v1.html`**. Đây là trang offline mới,
20ảnh gốc, dùng lại template v2 đã có; không dùng lại bộ22gói hoặc form3TallyQA.

1. Chọn **Lượt B — kiểm lại cả hai**, nhập ID thật khác **Khôi**.
2. Kiểm câu EN–VI, ảnh và **nhãn chốt đang hiển thị**. Lượt A đã có từ JSON
   thực của Khôi; không sửa lượt A hoặc VI trong phiên xác nhận này.
3. Nhập quan sát, chọn approved cho cả dịch/ảnh nếu đồng ý, Lưu từng mẫu.
   Nếu chưa rõ hoặc không đồng ý, giữ pending/rejected và ghi lý do.
4. **Tải JSON review**: `adjudication_final_20_reviewed_v2.json`, gửi lại.

Không cần 20mẫu đều cùng một ngườiB; mỗi mẫu vẫn cần đúng hai người khác
nhau và file tổng hợp không được mất quyết định của người đã làm. Không
duyệt lại980mẫu đã đạt. JSON có thể lưu/nạp giữa chừng bằng đúng trang này.
Nếu phải đổi câu/nhãn lần nữa, ghi vấn đề để tạo revision mới, không âm thầm
đổi lượt A đã lưu.

Lưu ý `repope_402b1ed58c3c09a0`: note người chốt còn nói ảnh không rõ và
“nhóm nghiêng về không có bàn ăn”. Trường hợp này vẫn pending; ngườiB cần
kiểm kỹ. Không ép yes/no chỉ để đủ1000approved, không gọi đây là gold chắc
chắn khi evidence thị giác chưa đủ.

## Phân bố và cách báo cáo

RePOPE candidate sau8sửa nhãn: **294yes/306no**, trước đó300/300. Giữ nguyên
600câu/383ảnh và các nhóm sampling; không thay/loại mẫu để ép cân bằng lại.
Đây là phân bố candidate còn chờQA, không phải kết quả inference hoặc mẫu
số FPR đã chạy. Sau final QA, freeze và báo đúng negative denominator.

TallyQA vẫn120 và61simple/59complex theo category đã ghi. Về annotation:
**112QA nguồn nguyên bản +5câu hỏi nguồn có nhãn đã sửa +3QA viết lại**.
Sensitivity120/117 vẫn loại đúng ba câu hỏi viết lại. Nhóm117 giữ câu hỏi
nguồn nhưng **có5nhãn được sửa**, không được mô tả là117QA/labels hoàn toàn
nguyên bản. Script ghi composition minh bạch, không thêm inference/metric
hoặc tự loại thêm5mẫu. Metrics hiệnnull/NOT_RUN.

Methodology có thể ghi:

> Human adjudication proposed thirteen label corrections and one Vietnamese
> wording correction. Original annotations and review histories were retained
> in a versioned overlay. All final annotations now have the required recorded
> attestations. One initially missing approval status was supplemented following
> an explicit user report of the reviewer's finalized decision; the original
> pending record and confirmation provenance were retained.

Không ghi toàn bộ1000mẫu đã QA hoặc toàn bộ labels là official. Các nhãn
human-corrected là quyết định của nhóm trước model evaluation, có thể còn
sai; ghi limitations và provenance, không chọn theo model predictions.

## Lệnh tái lập

Từ projectroot, đã khôi phục ảnh. Chọn outputs mới, không chạy lại prepare
để ghi đè registry/authorization:

```powershell
.venv/Scripts/python.exe scripts/import_adjudications.py stage --registry data/reviews/main_adjudication_import_v1/registry.json --output data/main/adjudicated_replay_v1/main_reviewed.csv --report reports/stage1/v21/replay_import.json
.venv/Scripts/python.exe scripts/run_main.py plan --config configs/baseline_v3_adjudicated_v1.yaml --report reports/stage1/v21/replay_plan.json
.venv/Scripts/python.exe reports/stage1/v21/verify_import.py
.venv/Scripts/python.exe -m pytest -q
```

JSONBthật đã nhận. Đã có bảnconfirmed dẫn xuất sau bổ sung missingstatus
theo người dùng; path gốc dưới đây vẫn giữ pending lịch sử của một mẫu.
Dùng bản `adjudication_final_20_reviewed_v2_confirmed_v1.json` khi replay đủQA:

```powershell
.venv/Scripts/python.exe scripts/import_adjudications.py stage --registry data/reviews/main_adjudication_import_v1/registry.json --review data/reviews/main_adjudication_import_v1/adjudication_final_20_reviewed_v2_confirmed_v1.json --output data/main/reviewed_replay_v1/main_reviewed.csv --report reports/stage1/v22/replay_import.json
```

Workflow tái dùng strict v2 importer: đúng packet/template/rowhashes, ảnh,
IDs/history/VI/observedlabel. A phải khớp nguyên record adjudication, B khác
ID. Một lần xuất pending không tạo20human approvals. Gate QA/freeze vẫn
chặn main; protocol hash bind registry/review/base/source files/runtime.

[Evidence/tests và danh sách thay đổi](../../reports/stage1/v21/completion.md).
