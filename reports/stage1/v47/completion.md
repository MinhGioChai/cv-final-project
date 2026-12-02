# Stage 1 v47 — Public GitHub update, 02 December 2026

The user requested publication. Changes were prepared in the clean publication
worktree and pushed to `MinhGioChai/cv-final-project`, branch `main`, as separate
commits with explicit purpose and scope:

| Commit | Change |
|---|---|
| `2b2f35616f7d08635bbff2526f581d7a37c0e143` | Saved-output CPU extensions, approval-gated text-only runner/configs/tests, optional NumPy CPU analysis dependency |
| `04b3aa9ed8d83d3f9ee38fcbba72b66ad123608a` | Paired source-image-cluster bootstrap and tests for the new48contrasts |
| `7d027f01e66fd6534b03f9b27a4fff688b356ea1` | Seven CPU tables/three figures, fulltext-only aggregate evidence,48CIs, two English Word supplements and B-focused report/presentation guidance |

The follow-up release-receipt commit records these already-published content
commits and the actual checks. It does not try to embed its own future hash.

## Verification actually run for this publication

- Public-worktree CPU suite: **670 passed,5 skipped,0 failed/errors,64.00s**.
  The5skips require private saved-output analysis. Tests imported source from
  the publication worktree, not the research checkout. NumPy2.2.6 was present;
  no models were loaded. Unit fixtures are not empirical benchmark evidence.
- Public figure replay:5figures from32aggregate rows and24savedCIs, no model
  calls or bootstrap. No historical figure was overwritten.
- Candidate/file credential-pattern audit passed. Exact new allowlists were
  staged; no `git add .`, root reset/pull, force-push or history rewrite.
- All48CI rows preserve the verified CSV/JSON hashes. Staged Git blobs match
  exact report bytes; frozen/new analysis-source hashes agree with Git blobs.
  Generated SVG whitespace is preserved using a narrowly scoped attribute,
  retaining figure-provenance hashes rather than rewriting image evidence.
- Both new Word supplements have no media or embedded files and are
  byte-identical to the previously rendered/inspected local documents.
  Original full IEEE Word, raw evidence, historical CI24 and research WIP
  are preserved. Only current README/completion documentation is updated
  in the research checkout; its branch and HEAD remain unchanged.

Public content head `7d027f0` was verified through GitHub's main-ref API.
All three content workflows subsequently completed successfully. The earlier
intermediate check had shown the results workflow running; the later actual
success statuses and URLs are retained in the release push receipt.

## Public/private boundaries and scientific status

Public: source/tests/configs, aggregateCSV/figures, method/provenance hashes,
and these two Word files under `reports/research_summary/`:

- `EN_VI_VLM_Text_Only_Results_Addendum_v1.docx` —6pages/7tables.
- `EN_VI_VLM_Text_Only_CI_Report_v1.docx` —4pages/4tables,48contrasts.

No new source photos, per-cell predictions, review JSON, private approval
messages, token/weights, master ZIP, raw casebook or full IEEEv3 Word were
published. The full IEEE Word still contains photos/raw and is shared privately.
The public clone supports CPU tests/aggregate inspection; recomputing from
raw requires the separately restored, hash-bound private evidence package.

B is the presentation focus but remains post-hoc; A remains primary frozen.
Text-only matches B. Bonferroni applies only to the four new I_BA contrasts;
other intervals are pointwise. M1/M2DONE and the historical M3Gemma13/16
validity deviation remain unchanged. No inference, bootstrap or new QA
in this publication session. Root completion history/handoffs remain local.

## Evidence and next action

[Release guide](../../releases/2026-12-02/README.md),
[verification](../../releases/2026-12-02/verification.json),
[actual CPU test XML](../../releases/2026-12-02/cpu_tests.xml).
Local preparation/integrity receipts:
`reports/maintenance/2026-12-02/publication_v2/`.

Team members can pull `main` and use the two public supplements plus the
privately shared IEEEv3 for manuscript integration. The three Word files
remain separate; final author/cover details, report integration/review,
slides and rehearsal are not claimed complete.
