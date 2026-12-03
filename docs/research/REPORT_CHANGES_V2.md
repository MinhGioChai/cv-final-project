# Các thay đổi report và exact prompts A–B

Ngày03/12/2026. Bản Word26trang có17ảnh và10FAQ: [tải tại đây](../../reports/research_summary/Danh_sach_17_anh_va_QA_thay_doi_v2.docx).

## Vai trò và trình tự

- Annotation3QA/13nhãn/1VI được chốt trước main inference; A và B dùng cùng final manifest và ảnh. Không sửa gold sau khi xem model outputs.
- A giữ primary frozen, instruction gốc và8tokens. B là post-hoc, instruction rõ hơn và32tokens. Ưu tiên B trong Results không biến B thành thiết kế từ trước.
- Không tách tác động riêng của prompt và budget; không claim B cải thiện mọi metric.
- ImageOptionB sourceRGB→processor được dùng trong cả outputA/B, khác nghĩa với ConditionB. Processor vẫn resize; Gemma896×896, pan-and-scan tắt.
- Parser giữ nguyên, chuẩn hóa rồi kiểm toàn đáp án; không rút số trong câu để cứu invalid.
- Text-only2880fullcells đã xong, so với imageB. 32smoke riêng; Gemma B loại16baseline_replication nhưng giữ16format_smoke thuộc2000Bcells.
- CI48contrasts:5000image-cluster draws/seed42; chỉ4I_BA thêm Bonferroni98.75%, còn lại pointwise95%. Không p-value/equivalence/causalvisionclaim.
- Mismatched images, paraphrase và factorialinstruction×budget chưa chạy. Giữ giới hạn sequentialreview, sourcePetlabels và repeatedtextprompts.

## Exact templates

Đọc nguyên văn từ hai YAML và đã đối chiếu rendered prompts của10.880experimental cells. `{question}` là câu hỏi final của mẫu; `{candidates}` là mapping8giống A–H cố định. Không dùng câu trước adjudication để mô tả ConditionA.

### object_existence

**EN — A, max_new_tokens=8**

```text
{question} Reply with only YES or NO.
```

**EN — B, max_new_tokens=32**

```text
{question}
Output exactly one answer: YES or NO.
Your entire response must be that answer only. Do not include an explanation, punctuation, or Markdown.
```

**VI — A, max_new_tokens=8**

```text
{question} Chỉ trả lời YES hoặc NO.
```

**VI — B, max_new_tokens=32**

```text
{question}
Chỉ xuất đúng một đáp án: YES hoặc NO.
Toàn bộ câu trả lời chỉ gồm đáp án đó. Không thêm giải thích, dấu câu hoặc Markdown.
```

### spatial

**EN — A, max_new_tokens=8**

```text
Is this statement true for the image: "{question}"? Reply with only TRUE or FALSE.
```

**EN — B, max_new_tokens=32**

```text
Is this statement true for the image: "{question}"?
Output exactly one answer: TRUE or FALSE.
Your entire response must be that answer only. Do not include an explanation, punctuation, or Markdown.
```

**VI — A, max_new_tokens=8**

```text
Mệnh đề sau có đúng với ảnh không: "{question}"? Chỉ trả lời TRUE hoặc FALSE.
```

**VI — B, max_new_tokens=32**

```text
Mệnh đề sau có đúng với ảnh không: "{question}"?
Chỉ xuất đúng một đáp án: TRUE hoặc FALSE.
Toàn bộ câu trả lời chỉ gồm đáp án đó. Không thêm giải thích, dấu câu hoặc Markdown.
```

### counting

**EN — A, max_new_tokens=8**

```text
{question} Reply with one nonnegative integer.
```

**EN — B, max_new_tokens=32**

```text
{question}
Output exactly one nonnegative integer, written using digits 0-9.
Your entire response must contain only the digits of your answer. Do not write a sentence, words, units, an explanation, punctuation, or Markdown.
```

**VI — A, max_new_tokens=8**

```text
{question} Chỉ trả lời một số nguyên không âm.
```

**VI — B, max_new_tokens=32**

```text
{question}
Chỉ xuất đúng một số nguyên không âm, viết bằng các chữ số 0-9.
Toàn bộ câu trả lời chỉ gồm các chữ số của đáp án. Không viết thành câu, không thêm từ ngữ, đơn vị, giải thích, dấu câu hoặc Markdown.
```

### fine_grained

**EN — A, max_new_tokens=8**

```text
{question} Choose from these breeds: {candidates}. Reply with one letter A–H.
```

**EN — B, max_new_tokens=32**

```text
{question}
Choose from these breeds: {candidates}.
Output exactly one uppercase letter from A to H corresponding to your answer.
Your entire response must be that letter only. Do not include an explanation, punctuation, or Markdown.
```

**VI — A, max_new_tokens=8**

```text
{question} Chọn trong các giống sau: {candidates}. Chỉ trả lời một chữ cái A–H.
```

**VI — B, max_new_tokens=32**

```text
{question}
Chọn trong các giống sau: {candidates}.
Chỉ xuất đúng một chữ cái in hoa từ A đến H tương ứng với đáp án.
Toàn bộ câu trả lời chỉ gồm chữ cái đó. Không thêm giải thích, dấu câu hoặc Markdown.
```

## Nguồn và ranh giới công bố

A: `configs/prompts_baseline_v1.yaml`. B: `configs/prompts_gemma_format_check_v1.yaml`. Xem thêm v34Results/Discussion, v41text-only, v44CI và v46presentationguide.

Yêu cầu mới của người dùng cho phép công bố chính Word minh họa17ảnh này; đây là ngoại lệ hẹp so với các bản Word/photo trước. Không đưa rawJSONL, privateZIP hoặc thư mụcảnh lên GitHub. Bản v1 local được giữ nguyên.

Theo yêu cầu cùng phiên, gỡ AGENTS.md khỏi cây Git hiện tại, giữ file và backup local; không viết lại Git history/pinned runtime. AGENT.md số ít không có trong tập file tracked. Đây là housekeeping, không phải thay đổi phương pháp nghiên cứu.
