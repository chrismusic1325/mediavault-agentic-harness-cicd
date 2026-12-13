**Class:** A (retrieval, no change requested)
**Route taken:** planner → reviewer
**Status:** The lesson text is confirmed, but the file path I was given as its source is not. Cite the lesson as retrieved from the lessons store, not as a file on disk.

**The lesson: "Stable and Bounded SQL Pagination"**
- Use parameterized `LIMIT ? OFFSET ?`.
- Cap the requested page size with `MAX_PAGE_SIZE = 100`.
- Compute large offsets safely.
- Use `id` as a secondary deterministic sort key when the primary sort field is not unique.
- In future work, keep pagination values parameterized and keep the sort deterministic. Test the maximum-page-size behavior directly, not only through controller logic.

**Citation:** The lessons store (MCP retrieval) returned it as `stable-pagination-sql.md`, project proj-lessons, classification internal, with a relevance score of 0.95. The retrieval tool labels its source as `.memory/reference/lessons/stable-pagination-sql.md`. The reviewer found no such file, and no `lessons/` directory exists under `.memory/reference/`. The text therefore matches the store's result but can't be checked against a file in the repository.

**Role outcomes**
- **Planner:** found the lesson and quoted it, with several related lessons: `pagination-contract.md`, `pagination-validation.md`, `controller-http-testing.md` and `repository-authority.md`.
- **Reviewer:**
  - Its own retrieval matched the planner's text and found no conflicting pagination lesson.
  - Neither the retrieval result nor the lesson body carries an entry id, date, review-by date or status.
  - It treats the lesson as advisory. The entry sits under `.memory/reference/`, so the project-memory "Review by" rule doesn't apply.

**Caveat:** The current source doesn't implement this lesson. `MAX_PAGE_SIZE` appears in no `.java` file. It appears only in `docs/module2` evidence files, which place that work in uncommitted stashes (`stash@{0}` and `stash@{1}`). `repository-authority.md` records the same gap. Per the project's rule, current source and Git state take precedence over memory.

I modified no files.