# Kết quả và gợi ý Discussion cho report

Ngày 30/11/2026 (Asia/Saigon). Đây là tài liệu phân tích từ kết quả đã có,
chưa phải toàn bộ report cuối. [Mở bộ bảng và biểu đồ](v2/index.html).
Figure v2 thay v1 vì đã dời nhãn số ở biểu đồ FPR để không đè lên CI;
dữ liệu, lựa chọn cases và mọi điểm ước lượng giống v1.

## Thiết kế cần ghi trước khi trình bày kết quả

1.000 mẫu / 783 ảnh, bốn tác vụ, cùng ảnh và GT cho EN–VI trong mỗi cặp.
Mỗi condition có 4.000 outputs (hai model × hai ngôn ngữ × 1.000 mẫu).
**A là baseline frozen chính**, prompt ban đầu và ngân sách 8 tokens.
**B là diagnostic hậu nghiệm**, cùng model/precision/processor/ảnh, nhưng đổi
cả output instruction và ngân sách thành 32 tokens. B không thay A và không
tách được tác động riêng của prompt khỏi token budget.

Preprocessing **Option B** (RGB ảnh gốc trước processor) được giữ ở cả hai
conditions; chữ B trong preprocessing khác chữ B trong diagnostic prompt.
Không training, không RQ3/RQ4 mới, không thay nhãn hoặc chạy thêm inference.

Accuracy/Exact Match tính trên toàn expected; invalid/failed/missing được
tính là không đúng. MAE chỉ tính trên các câu trả lời hợp lệ. Disagreement
và các lượt EN đúng/VI sai trong bảng paired chỉ tính trên jointly-valid;
luôn báo số cặp bị loại. Không gộp bốn tác vụ thành điểm tổng xếp hạng model.

## RQ1: FPR không đủ để mô tả chênh lệch ngôn ngữ

RePOPE có 600 mẫu: 306 âm / 294 dương, 383 ảnh; frame âm có 257 ảnh.
Toàn bộ RePOPE outputs hợp lệ. FPR có mẫu số 306, FNR có mẫu số 294,
Yes rate có mẫu số 600 cho mỗi model/condition/language.

| Condition | Model | FPR EN / VI (%) | FNR EN / VI (%) | Yes rate EN / VI (%) | ΔFPR VI−EN, pp [CI95%] |
|---|---|---:|---:|---:|---|
| A, primary | Qwen | 3,27 / 4,25 | 14,29 / 32,99 | 43,67 / 35,00 | +0,98 [−0,66; 2,68] |
| A, primary | Gemma | 13,40 / 11,76 | 6,46 / 10,54 | 52,67 / 49,83 | −1,63 [−5,23; 1,94] |
| B, post-hoc | Qwen | 3,59 / 4,58 | 15,65 / 31,97 | 43,17 / 35,67 | +0,98 [−0,33; 2,58] |
| B, post-hoc | Gemma | 19,28 / 20,92 | 4,42 / 5,78 | 56,67 / 56,83 | +1,63 [−2,69; 6,10] |

**Cách viết phù hợp:** Trong tập RePOPE được chọn, các ước lượng ΔFPR có
độ bất định bao gồm 0 ở cả hai model và cả hai conditions. Các kết quả này
chưa cung cấp bằng chứng interval rõ về khác biệt FPR EN–VI theo phương pháp
đã dùng; chúng cũng không chứng minh tương đương ngôn ngữ.

Qwen có FPR thấp nhưng FNR VI cao, kèm Yes rate VI thấp hơn EN. Vì thế,
không diễn giải FPR thấp thành khả năng grounding tốt hơn toàn diện.
Gemma B có Yes rate và FPR cao hơn A ở cả hai ngôn ngữ, trong khi FNR giảm.
Đây là mô tả hành vi quan sát được; chưa phải bằng chứng về cơ chế nội tại.

Dùng figures [03](v2/figures/03_repope_response_bias.svg) và
[05](v2/figures/05_repope_fpr_ci.svg), bảng
[binary_response_bias.csv](v2/tables/binary_response_bias.csv).

## RQ2: Hiệu năng theo tác vụ và coverage

| Condition | Model | Lang | RePOPE / 600 (%) | VSR / 120 (%) | TallyQA / 120 (%) | Pet / 160 (%) |
|---|---|---|---:|---:|---:|---:|
| A, primary | Qwen | EN | 91,33 | 78,33 | 80,83 | 84,38 |
| A, primary | Qwen | VI | 81,67 | 69,17 | 71,67 | 83,13 |
| A, primary | Gemma | EN | 90,00 | 63,33 | 45,00 | 90,63 |
| A, primary | Gemma | VI | 88,83 | 56,67 | 0,83 | 85,00 |
| B, post-hoc | Qwen | EN | 90,50 | 76,67 | 79,17 | 86,25 |
| B, post-hoc | Qwen | VI | 82,00 | 70,00 | 75,00 | 83,75 |
| B, post-hoc | Gemma | EN | 88,00 | 58,33 | 51,67 | 91,25 |
| B, post-hoc | Gemma | VI | 86,50 | 50,00 | 54,17 | 86,25 |

Các giá trị làm tròn hai chữ số thập phân theo quy tắc half-up; CSV giữ
full precision. Không so độ khó các dataset chỉ từ các accuracy trên đây.
Hình [01](v2/figures/01_accuracy.svg) dùng một chữ số thập phân theo formatter
Matplotlib, nên các điểm đúng giữa hai giá trị có thể làm tròn khác bảng.

Baseline A có 146 invalid / 4.000 cells: Qwen VI 7 (đều TallyQA, số âm);
Gemma EN 22 (20 TallyQA, 2 Pet); Gemma VI 117 (đều TallyQA).
B có 4.000/4.000 valid. Cả hai conditions đều không có failed/missing trong
grid phân tích. Invalid là lỗi tuân thủ output protocol, khác lỗi load/generate.

### TallyQA: phân biệt đúng định dạng với đếm đúng

| Model / condition | EN valid / 120 | VI valid / 120 | EN MAE valid | VI MAE valid |
|---|---:|---:|---:|---:|
| Qwen A | 120 | 113 | 0,3833 | 0,3540 |
| Gemma A | 100 | 3 | 0,6600 | 1,0000 |
| Qwen B | 120 | 120 | 0,4167 | 0,4500 |
| Gemma B | 120 | 120 | 0,8500 | 1,1417 |

Không dùng MAE trên 3 outputs hợp lệ của Gemma A VI để xếp hạng với 120
outputs ở B. Gap accuracy A của Gemma (VI−EN = −44,17 pp) chịu ảnh hưởng
lớn từ 117 invalid; nó đo hiệu quả theo giao thức, không chỉ năng lực đếm.
B giúp tất cả outputs đúng format, nhưng vẫn còn các dự đoán đếm sai.
Không dùng parser mềm hoặc trích một số từ câu dài để sửa primary score.

Bảng [tallyqa_120_117.csv](v2/tables/tallyqa_120_117.csv) báo thêm sensitivity
117 mẫu, loại đúng ba QA viết lại trước inference, giữ năm câu có GT đã
được sửa qua QA. Sensitivity không thay primary 120; các CI gap vẫn giữ
cùng kết luận định tính về việc có/không chứa 0.

### Paired evaluation và response bias

Qwen A RePOPE: 62 cặp EN đúng/VI sai so với 4 cặp theo chiều ngược lại
(600/600 jointly valid). Điều này giải thích gap accuracy −9,67 pp;
không cần suy từ hai accuracy trung bình độc lập.

Gemma A TallyQA chỉ có **3/120 jointly-valid pairs**: disagreement 1/3
không đại diện cho toàn bộ 120. Qwen A TallyQA có 113/120 jointly-valid;
Pet Gemma A có 158/160. Báo excluded pairs cạnh mọi disagreement rate.

Gemma VSR: disagreement A = 26/120 (21,67%), B = 16/120 (13,33%), trong
khi accuracy VI giảm 68/120 → 60/120. B trả TRUE ở 114/120 câu VI (95%)
dù GT TRUE là 60/120. Đây là ví dụ rõ rằng agreement cao và format hợp lệ
có thể đi cùng dự đoán lệch về một nhãn; không khẳng định cơ chế gây lệch.

Dùng [paired_en_vi.csv](v2/tables/paired_en_vi.csv),
[condition_changes.csv](v2/tables/condition_changes.csv) và
hình [04](v2/figures/04_format_and_bias.svg).

## Cách dùng CI trong report

95% percentile bootstrap, 5.000 resamples, seed42, cluster theo
(image_namespace, image_id), giữ các câu hỏi và cặp ngôn ngữ cùng ảnh,
pooled-row weighting. Đây là **pointwise intervals**, chưa điều chỉnh
multiple comparisons; không báo p-value hoặc equivalence test.

Primary A accuracy gap có CI không chứa 0 ở Qwen RePOPE/TallyQA và
Gemma TallyQA/Pet. Đọc Gemma TallyQA cùng caveat format ở trên.
Diagnostic B có CI không chứa 0 ở Qwen RePOPE và Gemma VSR/Pet.
Gemma B TallyQA gap +2,50 pp có CI [−5,00; 9,17], chưa hỗ trợ kết luận
VI tốt hơn EN trên tác vụ này.

CI A chứa/không chứa 0 so với CI B **không phải** kiểm định thay đổi B−A.
Cũng chưa có CI hiệu ứng Qwen−Gemma. Không suy các so sánh ấy từ việc hai
intervals có chồng nhau hay không. Các intervals conditional trên bộ mẫu
đã chọn và frame đủ điều kiện; chưa bao trùm uncertainty từ training,
dịch/nhãn hoặc toàn bộ population. Dùng hình
[02](v2/figures/02_paired_accuracy_ci.svg) và
[paired_ci.csv](v2/tables/paired_ci.csv).

## Bộ ví dụ định tính và giới hạn

Casebook nội bộ tại `results/report_assets/v2/index.html`: 21 mẫu,
168 outputs thật, phủ 7 RePOPE / 5 VSR / 6 TallyQA / 3 Pet.
Mỗi mẫu có ảnh, EN/VI, frozen GT, raw/parsed/status, prompts, protocol,
source file/line/cell ID và image hash. `selection_audit.json` lưu tiêu chí,
số mẫu đủ điều kiện và ba slot trống; không bù bằng ví dụ khác.

Chọn có chủ đích, tie-break SHA256 với seed42, gồm cả cải thiện và regression.
Các ví dụ minh họa pattern đã đo, không dùng tần suất trong casebook để ước
lượng lỗi toàn tập. Ghi chú đọc ảnh của assistant nằm ở
`results/report_assets/v2/case_notes.md`; chưa phải vòng human review mới.
Không thay nhãn hoặc review proof từ phân tích sau inference.

Pet là tám giống chó đã chọn với mapping A–H, không phải 37-way Pet.
Nhãn giống kế thừa official source theo ngoại lệ được nhóm duyệt; không ghi
thành hai người có chuyên môn nhận diện giống. Dữ liệu được chọn theo quota,
không đại diện phân bố tự nhiên. So sánh latency giữa model/condition cũng
không được kiểm soát hoàn toàn phần cứng; bộ figures này không xếp hạng tốc độ.

## Việc còn lại trước nộp và thuyết trình 03/12/2026

1. Nhóm đọc casebook, chọn vài ví dụ giải thích được rõ; ghi rõ chỗ ảnh mơ
   hồ, không gán nguyên nhân không có evidence. Không duyệt lại hoặc sửa GT.
2. Viết report cuối: Problems/RQ, Related Work, Method, Results, Discussion,
   Limitations và reproducibility appendix. Đối chiếu literature/novelty với
   CLAIM và counterfactual VLM trước khi viết khẳng định đóng góp; phiên này
   chưa thực hiện tra cứu literature mới.
3. Chuẩn bị slides, rehearsal và rà soát các con số/captions theo CSV.
4. Chuẩn bị các commit có phạm vi rõ và gói tái lập; review Git boundaries
   trước khi push. Casebook có ảnh/raw và private ZIP không đưa public.

M1/M2 giữ DONE. M3 lịch sử không tự đánh dấu pass: Gemma baseline smoke
13/16 valid, dù main outputs đã đủ. Báo minh bạch, không sửa lại lịch sử gate.
