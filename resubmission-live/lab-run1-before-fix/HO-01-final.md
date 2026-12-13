The retrieval returned six prior MediaVault lessons, all classified internal. Four bear directly on pagination compatibility, and two are process lessons that came up with them. The returned lessons are stored under `.memory/reference/lessons/`.

**Pagination compatibility lessons**

1. **`pagination-contract.md`, "Preserve the Plain-Array Pagination Contract"** (score 0.95)
   - Existing consumers expect a plain JSON array.
   - Add pagination incrementally with optional `page` and `size` parameters instead of switching to a page envelope.
   - If both parameters are omitted, keep the full-list behavior.
   - Keep the plain-array response until a deliberate API-contract revision is approved.
2. **`stable-pagination-sql.md`, "Stable and Bounded SQL Pagination"** (score 0.72)
   - Use parameterized `LIMIT ? OFFSET ?`, and cap the page size with `MAX_PAGE_SIZE = 100`.
   - Compute large offsets safely.
   - Use `id` as a secondary sort key when the primary sort field isn't unique.
   - Test the maximum page size, not only the controller logic.
3. **`pagination-validation.md`, "Validate Pagination at the Controller Boundary"** (score 0.64)
   - Reject bad input before it reaches the DAO.
   - `page` is zero-based. Reject `page < 0` and `size < 1`.
   - Return HTTP 400 if only one of `page` or `size` is supplied.
   - Tests should confirm the DAO isn't called for invalid input.
4. **`controller-http-testing.md`, "Controller Tests Must Prove the HTTP Contract"** (score 0.64)
   - Assert `BAD_REQUEST` explicitly, because an exception-only check can't tell a 400 from another error.
   - Verify the exact DAO arguments for valid requests.
   - Prove the DAO is never called when validation fails.

**Process lessons from the same query**

5. **`repository-authority.md`** (score 0.64): An earlier planning session trusted memory that said DAO pagination was implemented. `main` had no pagination overload, no `MAX_PAGE_SIZE`, and no parameterized LIMIT/OFFSET. Check any status-style memory entry against the repository before planning from it, and report any disagreement.
6. **`reviewer-readonly.md`** (score 0.57): Keep write, edit and shell tools off the Reviewer role, so it can't hide a defect and then approve its own change.

**Consistency with project memory:** Lessons 1–3 match `decision-002`, `decision-003` and `decision-004`, which are all active and unexpired. I read only `decision-002` directly; the other two I matched from their index summaries.

**Not yet verified:** No one has checked the repository's current pagination state. `decision-002` says the DAO work has started and the controller is incomplete, but lesson 5 warns that a claim like that can be wrong. Before planning, I'd compare that claim against the code. I haven't started planning.