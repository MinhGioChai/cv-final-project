# Ba TallyQA custom reannotations — quyết định 26/11/2026

Nhóm đã chọn giữ ba ảnh và thay QA mơ hồ bằng ba QA do nhóm cung cấp. Đây là
quyết định trước main inference, không dựa trên model accuracy. Không thay
ảnh khác hoặc lấy thêm mẫu để ép lại quota 60 simple/60 complex.

## Bản ứng viên hiện tại và provenance

Hiện dùng registry `data/reviews/tallyqa_revisions_v1/revisions_v2.json`,
manifest đã duyệt `data/main/tallyqa_confirmed_v2/main_reviewed.csv` và config
riêng `configs/baseline_v3_tally_confirmed_v2.yaml`. Đã nhập proof thật3/3 của
Khôi và Nguyễn Đăng Minh; main975đạt/25còn chờ, chưa freeze. [Evidencev20](../../reports/stage1/v20/completion.md).
Sau đó người dùng cho nhập25resolutions vào candidate **baseline_v3_adjudicated_v1.yaml**:
Sau nhậnfollowup20 và explicitconfirmation của mẫu cuối27/11, main đã
**1.000/1.000đạtQA**. Candidate hiện `configs/baseline_v3_reviewed_v1.yaml`,
chưa freeze; [evidence](../../reports/stage1/v22/completion.md).
Manifest/config pending `tallyqa_revised_v2`/`baseline_v3_tally_revisions_v2.yaml`
vẫn giữ nguyên để truy vết trạng thái trước khi nhận proof.
Default Option B config và các draft/source manifests vẫn giữ nguyên.
V1 giữ nguyên bản ghi “bị socola” chưa xác nhận; V2 ghi câu “phủ socola” theo
trả lời của người dùng, liên kết SHA của V1 và lời xác nhận mới.

| Sample ID | QA nguồn (EN / VI; count) | QA mới (EN / VI; count) |
|---|---|---|
| `tallyqa_18a514b89512e38e` | How many big bolders? / Có bao nhiêu tảng đá lớn?; **4** | How many bears are there in the picture? / Trong ảnh có mấy con gấu?; **1** |
| `tallyqa_4863b475857fedf2` | How many vehicles are to the right of the smart car? / Có bao nhiêu phương tiện ở bên phải chiếc xe Smart?; **2** | How many orange poles are there in the picture? / Có bao nhiêu cái cột màu cam trong ảnh?; **4** |
| `tallyqa_d585c8d8041875b7` | How many donuts are there in photo? / Có bao nhiêu cái bánh donut trong ảnh?; **4** | How many chocolate donuts are there in the picture? / Trong ảnh có bao nhiêu cái bánh donut phủ socola?; **2** |

Giữ sample ID, image ID/path/SHA, source split/revision/record SHA. Nguồn vẫn
là TallyQA, nhưng annotation mới được đánh dấu `annotation_origin=custom_reannotated`,
`data_source=custom_reannotated`, version và record hash riêng. Không mô tả
nhãn mới là official annotation. `metadata.annotation_revision.original_row`
giữ toàn bộ row cũ, bao gồm EN/VI/GT/category và lịch sử A/B. Registry bind
SHA manifest gốc, JSON nhận nguyên bytes, quyết định nhóm và xác nhận sửa VI.
Ground-truth source mới chỉ rõ custom revision; source record hash vẫn truy
về bản gốc, không giả thành hash của QA mới.

## Human QA: đã nhận đủ xác nhận cho phiên bản mới

JSON `data/reviews/tallyqa_revisions_v1/tallyqa_three_revision_confirmed_v1.json`
đã strict-validate: hai ID Khôi/Nguyễn Đăng Minh cùng approved EN–VI/ảnh/count
và classification trên đúng revision V2. Cả ba QA đã approved, không cần
làm lại form. SHA của proof được bind vào manifest/protocol kế hoạch mới.

Audit trước khi nhận proof (v19) được giữ để phân biệt với lượt duyệt mới:

Cả ba row gốc có reviewer A **mơ**, B **Lanh**. Hai người đã duyệt bản dịch
câu cũ nhưng image QA cũ bị rejected. File 28 mẫu có adjudicator **Khôi**;
ba mẫu này `needs_discussion`, `resolved_ground_truth=null`, QA mới nằm trong
notes. Các bằng chứng đó chưa phải hai approval gắn với QA mới. Người dùng
cho biết hai người đã xây dựng/kiểm tra câu mới; chưa tìm thấy hai bản ghi
xác nhận phiên bản cuối. Không suy lời xác nhận sửa “phủ” thành approval QA.

Workflow đã dùng **`exports/tallyqa_three_revision_confirmation_v2.html`** (offline, ba ảnh gốc):

1. Người đã thực sự kiểm chọn lượt A, nhập ID thật, xác nhận EN–VI/ảnh,
   số đếm, simple/complex; chọn approved nếu đồng ý rồi Lưu, Tải JSON.
2. Người thứ hai nạp JSON đó, chọn lượt B, dùng ID khác và xác nhận ba mẫu.
3. Gửi JSON `tallyqa_three_revision_confirmed_v1.json` lại. Tên file theo
   schema v1; context bên trong bắt buộc bind **revision v2** và hashes đúng.

Không cần làm lại 28 mẫu hoặc các gói đã đạt. ID mơ/Lanh chỉ là thông tin
truy vết lượt cũ, không tự gán họ làm người duyệt mới. Hai người thực sự đã
kiểm có thể ghi nhận việc đã làm, tại thời điểm hiện tại; không backdate.
Form không tự điền ID/approval. A một mình, hai ID trùng, sai count, thiếu
equivalence, khác revision hoặc bất đồng phân loại đều chưa đủ điều kiện.
Chữ “chocolate” trong EN và “phủ socola” trong VI cũng phải được hai người
xác nhận là cùng tập đối tượng cần đếm.

## Simple/complex và phân bố

Tham chiếu [TallyQA, arXiv:1810.12440](https://arxiv.org/abs/1810.12440):
simple chủ yếu đếm đối tượng trực tiếp; complex có điều kiện thuộc tính,
quan hệ hoặc suy luận. Gợi ý cho câu mới: gấu **simple**, cột cam **complex**
(màu), donut chocolate **complex** (thuộc tính). Đây là gợi ý ban đầu ởv19,
không phải nhãn được áp chỉ để giữ quota hoặc thay cho quyết định human.

Phân bố bản pending trước đó:59simple/58complex/3needs_confirmation. File
human review cuối thống nhất **S/C/S**, nên bản đã nhập có **61simple(50,83%)/
59complex(49,17%)**,0pendingclassification. Donut simple khác gợi ý complex
ban đầu; giữ consensus thật và ghi rõ đây là category của custom QA, không
phải official annotation. Không thêm/loại mẫu để ép60/60. Count-bin lưu từng row.

## Evaluation và cách viết report

Main vẫn 600 RePOPE +120 VSR +120 TallyQA +160 Pet =1.000 mẫu/783 ảnh,
4.000 expected cells. Sau adjudication v21, TallyQA gồm **112 QA nguyên bản,
5 câu hỏi nguồn có nhãn được sửa và 3 QA viết lại**. Mask117 giữ câu hỏi nguồn,
bao gồm5label-corrected samples; không gọi117QA/labels hoàn toàn nguyên bản.
Sau main run thật, cùng một file predictions cho mỗi model được chấm trên
full120 và original-only117. Script tái sử dụng evaluator/paired rows hiện
có, kiểm toàn bộ raw trước khi lọc; không che record lỗi ở ba mẫu bị mask.
Hai bảng là sensitivity analysis của cùng benchmark, không inference lại.

Metric gồm exact match (all expected và valid-only), MAE trên valid outputs,
coverage/invalid/failed/missing, jointly-valid paired disagreement và bốn ô
paired correctness; mọi denominator được ghi rõ. Hiện metrics **null/NOT_RUN**.
Không sửa RQ1 negative-only ΔFPR, bootstrap, parser, model pins hoặc prompts
template. Nội dung câu hỏi của đúng ba mẫu làm thay đổi 12 prompt cells.

Methodology có thể ghi lúc này:

> During human QA, the group selected three visually ambiguous TallyQA QA
> pairs for same-image custom reannotation. Original annotations and review
> histories were retained. The candidate retains 117 original questions,
> five of which have proposed human-corrected labels, and three rewritten
> QA pairs verified by two reviewers. The final rewritten questions,
> translations, counts and custom category decisions are bound to a
> versioned confirmation record; source annotations remain preserved.

Proof thật đã import cho đúng ba QA; không suy thành toàn main đã QA. Limitations:
ba QA không phải annotation nguyên bản, có thể dễ hơn và làm thay đổi phân
bố độ khó; original-only117 kiểm độ nhạy của nhận định EN–VI. Không mô tả đây
là sửa nhãn để tăng accuracy.

## Lệnh tái lập, chạy từ project root

Không chạy lại initializer hoặc ghi đè artifacts cũ. Sau khi khôi phục ảnh
theo hướng dẫn nhóm, có thể replay sang paths mới:
Các lệnh đầu tiên dưới đây replay **bản pending lịch sử v19**; lệnh nhận
proof ở khối tiếp theo tạo bản confirmed. Không nhầm hai trạng thái.

```powershell
.venv/Scripts/python.exe scripts/revise_tallyqa.py stage --registry data/reviews/tallyqa_revisions_v1/revisions_v2.json --output data/main/tallyqa_replay_v2/main_reviewed.csv --report reports/stage1/v19/replay_staging.json
.venv/Scripts/python.exe scripts/revise_tallyqa.py export --registry data/reviews/tallyqa_revisions_v1/revisions_v2.json --html exports/tallyqa_confirmation_rebuild_v2.html --report reports/stage1/v19/replay_export.json
.venv/Scripts/python.exe scripts/run_main.py plan --config configs/baseline_v3_tally_revisions_v2.yaml --report reports/stage1/v19/replay_plan.json
.venv/Scripts/python.exe scripts/evaluate_tallyqa_sensitivity.py --manifest data/main/tallyqa_revised_v2/main_reviewed.csv --output reports/stage1/v19/replay_sensitivity_plan.json
.venv/Scripts/python.exe reports/stage1/v19/verify_integration.py
.venv/Scripts/python.exe -m pytest -q
```

**Đã nhận JSON thật** tại đường dẫn dưới đây. Tái lập validate/import sang
paths mới (manifest confirmed chính thức đã có sẵn):

```powershell
.venv/Scripts/python.exe scripts/revise_tallyqa.py validate --registry data/reviews/tallyqa_revisions_v1/revisions_v2.json --review data/reviews/tallyqa_revisions_v1/tallyqa_three_revision_confirmed_v1.json --require-approved --report reports/stage1/v19/returned_confirmation.json
.venv/Scripts/python.exe scripts/revise_tallyqa.py stage --registry data/reviews/tallyqa_revisions_v1/revisions_v2.json --review data/reviews/tallyqa_revisions_v1/tallyqa_three_revision_confirmed_v1.json --require-approved --output data/main/tallyqa_confirmed_replay_v2/main_reviewed.csv --report reports/stage1/v20/confirmed_replay.json
```

Sau này, chỉ khi có predictions main thật, thêm `--predictions <raw.jsonl>`
vào script sensitivity và dùng manifest đã freeze tương ứng. CLI không gọi GPU.

## Gates và phần cần nối tiếp

**M1 DONE, M2 PENDING, M3 NOT_RUN.** Main chưa freeze/receipt hoặc main
GPU run. **1.000/1.000 mẫu đủ cả hai gate**, cả3customQA và25adjudications
đã có đủ xác nhận, gồm13sửa nhãn nguồn (8RePOPE,5TallyQA). Không cần review lại.
Sau đủQA mới chốt final config/manifest/protocol/receipt, main
GPU smoke bốn task, rồi main inference được nhóm cho phép.

Evidence mới nhất: [stage1 v22](../../reports/stage1/v22/completion.md);
[v19](../../reports/stage1/v19/completion.md) giữ trạng thái trước nhận proof.
