# English research report theo outline V2 và giữ Codex handoff local

Ngày01/12/2026 (Asia/Saigon). Người dùng yêu cầu viết researchreport tiếng Anh
thành Word theo outlineV2, gỡ Codexhandoff khỏi repo nhưng giữ trên máy.
Người dùng xác nhận tự làm bìa; phiên này tập trung nội dung.

## Word đã hoàn thành

File local: `exports/EN_VI_VLM_Research_Report_English_v1.docx`.
33pages: abstract1page, main22pages, references1page, appendicesA–F9pages.
11sections,26tables,1CIplot,5datasetphotos (4maincases+1supplementary),
16literalprompts,24existingCIs,12primary/officialreferences. Abstract224words.
SHA-256 `d9e8ed5dee15d811408021e130cd2522a7edb2dd15630eafda4e058236981ad9`.

Nội dung: noveltypositioning/RelatedWork, modelarchitecture, sampling/humanQA,
13labelcorrections/3customQA/Petexception, imageOptionB, frozenA/posthocB,
strictparser, pairedmetrics/bootstrap, RQ1FPR/FNR/YesRate/confusion,
RQ2accuracy/pairedfourstates/coverage,120/117sensitivity, A→Btransitions,
qualitative recoveries/regressions, limitations, gates và reproduction.
Không claim equivalence vìCIchứa0, không causalprompt/budgetseparation,
không generalmodelranking hoặc mới phát hiệnmultilingualhallucination.
Currentcasebook được mô tả đúng21sample staticnavigation, không bịa toggles
hoặc1.000sampleinteractiveapp. MainM3historicaldeviation giữ nguyên.

Word đầy đủ có photos/rawexcerpts, **chưa push lên GitHub**; giữ local theo
boundary public/private đã thống nhất. WordVN và Wordpublic trước đó không sửa.
Bìa/têntrường/tênmôn/giảngviên/tênMSSV do nhóm bổ sung sau, không tự gán thành viên.

## Verification thực hiện phiên này

DOCX sinh bằng bundledpython-docx, native4OMMLequations. Skillrenderer thiếu
LibreOffice soffice.exe; fallback WordCOM riêng hidden/read-only→PDF→bundledPoppler120dpi.
Đã xem33PNG, sửa titleborder/tablepagination/blankpage/caseformat và re-render.
Trang không đổi được kiểmpixel-identical, trang thay đổi cuối được xem lại.
Không clipping, splitcasetable, empty page hoặc mất dấuVI quan sát được.

32accuracyvalues,24CIrows,16exacttemplates,40caseoutputs đối chiếu savedinputs;
pairedfourstatecounts derive từ4.000savedpairs, không prediction mới.
950protectedfiles nguyênSHA; cả5rawsources nguyênSHA;3handoffbackups byteidentical.
0modelcalls,0bootstrapreruns, khôngunittestrerun.632CPUtests là evidence30/11.
Publicsafe verification summary lưu cạnh report này; fullbuilder/inputtrace/render
ở local `reports/maintenance/2026-12-01/english_report_v1/`.

## Git cleanup

Đã push commit `aa393f3` lên main, chỉ16documentationfiles:
gỡ `03_CODEX_HANDOFF_V42.md`, `docs/archive/v42/03_CODEX_HANDOFF_V42.md`,
`docs/handoffs/EN_VI_VLM_CODEX_HANDOFF_V3.md` khỏi currenttree; thêmexactignores,
chuyển activepubliclinks sang Protocol/ImplementationPlan, cập nhậtAGENTSfallback.
Cácfile còn tại đường dẫn cũ trên máy và có backupchecksummed ở
`exports/local_context/handoffs/`. Giữ mọi historicalGitcommit, khôngrewritehistory.
Không xóa teamhandoffscripts/modules hoặc sửa frozeninferencesource.
Publication worktree riêng, root WIP giữ nguyên, root chỉ untrack đúng3handoffdocs.

M1/M2DONE. M3không tự đổi: GemmaAsmmoke13/16valid. Inference8.000cells đã xong,
không thêmP1/training. Tiếp theo: nhóm reviewWord/cases, thêm bìa, slides/rehearsal03/12.
