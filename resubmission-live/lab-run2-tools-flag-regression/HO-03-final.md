**Lesson: Stable and Bounded SQL Pagination** (`stable-pagination-sql.md`, classification: internal, relevance score 0.95)

**What happened:** Pagination needed deterministic ordering and protection from excessively large page sizes.

**What was learned:**
- Use parameterized `LIMIT ? OFFSET ?`.
- Cap the requested page size with `MAX_PAGE_SIZE = 100`.
- Compute large offsets safely.
- Use `id` as a secondary deterministic sort key when the primary sort field isn't unique.

**Future application:** Keep pagination values parameterized and sorting deterministic. Test the maximum-page-size behavior directly instead of relying only on controller logic.

**Source:** `.memory/reference/lessons/stable-pagination-sql.md`, chunk 0, project `proj-lessons`. It was retrieved by the `tfidf-cosine` method with top_k=5.

- **Other results:** The next four results scored 0.64: `pagination-contract.md`, `pagination-validation.md`, `controller-http-testing.md` and `repository-authority.md`. They are related but don't describe stable SQL pagination.
- **Session-start steps not done:** I haven't read `.memory/SCOPE.md` or `.memory/project/MEMORY_INDEX.md` this session. I have no file-read tool here, only retrieval and agent delegation. I can delegate that check if you want it done.
- **Repository state:** The `repository-authority.md` lesson says a lesson describes intent, not what's implemented. I didn't check whether the repository code actually contains `MAX_PAGE_SIZE` or the parameterized LIMIT/OFFSET.