The agent retrieved six prior MediaVault lessons. The main one for compatibility is that pagination must keep the plain-array response. It couldn't run the CLAUDE.md session-start memory checks, so those are still open.

## Compatibility lesson
**Preserve the plain-array pagination contract** (`.memory/reference/lessons/pagination-contract.md`):
- Pagination can be added step by step with optional `page` and `size` parameters. The response doesn't have to become a page envelope right away.
- When both parameters are omitted, the endpoint must return the full list, and the existing plain-array response must stay.
- Moving to an envelope or cursor pagination counts as an API-contract revision. That needs deliberate approval first.

## Supporting lessons
- **Controller validation:**
  - `page` is zero-based.
  - Reject `page < 0` and `size < 1`.
  - Return HTTP 400 if only one of the two parameters is given.
  - Reject bad input before it reaches the DAO.
- **Controller tests:**
  - Assert `BAD_REQUEST`.
  - Verify the exact DAO arguments for valid requests.
  - Verify the DAO is never called when validation fails.
  - Checking only that an exception was thrown isn't enough.
- **SQL:**
  - Use parameterized `LIMIT ? OFFSET ?`.
  - Cap page size with `MAX_PAGE_SIZE = 100`.
  - Compute large offsets safely.
  - Add `id` as a secondary sort key when the primary sort field isn't unique.
  - Test the cap at the DAO level.
- **Repository authority:**
  - An earlier memory entry claimed DAO pagination was done, but `main` had none of it.
  - Compare any "already implemented" memory claim with the current code. Report disagreements instead of picking a side.
- **Reviewer role:** Keep the reviewer read-only. This only matters if the work uses a separate reviewer.

## Open items
- **Scope check not done:** The agent only had the retrieve tool. It couldn't read `.memory/SCOPE.md`, the project memory index, or `.memory/knowledge/`. The lessons are labelled MediaVault, but the scope check CLAUDE.md requires hasn't happened. No `Review by` dates were checked either.
- **Review dates:** The lessons are in `.memory/reference/`, not `.memory/project/`, so the `Review by` rule doesn't clearly apply to them.
- **Branch mismatch:** Git shows branch `master` with a single commit, while the main branch is named `main`. Check which branch holds the real pagination state before planning.
- **Gaps:** Nothing was retrieved on cursor versus offset pagination, or on API versioning and deprecation.

I can run the scope and memory-index checks next, with an agent that has file-read tools. Do you want me to?