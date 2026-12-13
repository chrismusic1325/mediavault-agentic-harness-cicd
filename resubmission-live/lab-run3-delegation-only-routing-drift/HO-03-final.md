The lesson is **"Stable and Bounded SQL Pagination"**.

**Source:** `.memory/reference/lessons/stable-pagination-sql.md`
- Project: `proj-lessons`
- Classification: `internal`
- Chunk index: 0
- Retrieval score: 0.95 (tfidf-cosine)

**What it says:**
- **What happened:** "Pagination needed deterministic ordering and protection from excessively large page sizes."
- **What was learned:** "Use parameterized `LIMIT ? OFFSET ?`, cap requested page size with `MAX_PAGE_SIZE = 100`, compute large offsets safely, and use `id` as a secondary deterministic sort key when the primary sort field is not unique."
- **Future application:** "Keep pagination values parameterized, preserve deterministic sorting, and test the maximum-page-size behavior rather than relying only on controller logic."

**Caveats:**
- The lesson covers offset pagination with an `id` tie-breaker. It says nothing about keyset or cursor pagination.
- The retrieval returned no review-by date, entry ID or entry date. I can't say whether the entry is current, and I haven't checked the file itself.
- Related lessons were also returned: `pagination-contract.md`, `pagination-validation.md`, `controller-http-testing.md` and `repository-authority.md`.
- `repository-authority.md` records a case where memory said DAO pagination was implemented but `main` lacked it. Check the current code before relying on this lesson.