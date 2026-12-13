**Class:** A (retrieval, no change requested)
**Route taken:** lessons-planner → lessons-reviewer

**Planner outcome**
- It retrieved six lessons from the retrieval service. Five concern pagination and one doesn't.
  - `pagination-contract`: add optional `page` and `size`, keep the plain-array response, and return the full list when both are omitted.
  - `pagination-validation`: validate at the controller. `page` is zero-based. `page < 0` and `size < 1` return 400. A lone `page` or `size` returns 400.
  - `stable-pagination-sql`: use parameterized `LIMIT ? OFFSET ?`, cap the size at 100 (`MAX_PAGE_SIZE`), add `id` as a tie-break sort key, and compute large offsets safely.
  - `controller-http-testing`: assert `BAD_REQUEST`, check the exact DAO arguments, and prove the DAO is never called on invalid input.
  - `repository-authority`: memory once claimed DAO pagination existed when the repo had none, so compare memory against source.
  - `reviewer-readonly` is not about pagination.
- Project decisions 002, 003 and 004 agree with these lessons. The reason for keeping a plain array is that an envelope such as `{content, totalElements}` would break the existing React consumers.

**Reviewer outcome**
The reviewer confirmed most of the planner's claims, found two gaps, and ruled that the result was not final as submitted.
- **Confirmed:**
  - The scope is MediaVault.
  - No `Review by` date has passed. The earliest is 2027-01-25.
  - Decisions 002, 003 and 004 match the planner's summary.
  - The memory-versus-source mismatch is real. Decisions 002–004 and the status file say the DAO pagination work exists, but source has no `MAX_PAGE_SIZE`, no `OFFSET`, and no `page` or `size` parameters in `MediaItemController`. Git has one commit and one branch, `master`, so no other branch holds that work.
- **Corrected:** The planner cited the lessons as files under `.memory/reference/lessons/`. That directory doesn't exist, so the lessons come only from the retrieval service. I couldn't check them against the repo.
- **Added:** The planner skipped `pagination-open-questions.md`. It defers three questions: a page envelope, frontend controls, and pagination of collection endpoints. They must not block the media-item work, and decisions 002–004 stay authoritative.

**Final status:** Complete, with caveats.
- **Prior decision:** Add optional `page` and `size` to the media-item endpoint. Keep the plain JSON array. Validate at the controller with the rules above. Use parameterized `LIMIT ? OFFSET ?` with a cap of 100 and an `id` tie-break.
- **Implementation state:** Treat DAO pagination as not implemented. The memory says otherwise, so the next step is the DAO, the controller and tests together, not the controller alone.
- **Provenance:** The six lessons are unverifiable against the repo.
- **Out of scope:** An envelope, total counts, frontend controls and collection endpoints.
- **Needs your decision:** Memory and source disagree about the DAO. Please confirm whether that work exists on another branch or machine. Otherwise it should be treated as unstarted before planning.

No files were changed.