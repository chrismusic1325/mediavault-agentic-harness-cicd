**Lesson: Stable and Bounded SQL Pagination**

- **What happened:** Pagination needed deterministic ordering and protection from excessively large page sizes.
- **What was learned:**
  - Use parameterized `LIMIT ? OFFSET ?`.
  - Cap the requested page size with `MAX_PAGE_SIZE = 100`.
  - Compute large offsets safely.
  - Use `id` as a secondary deterministic sort key when the primary sort field isn't unique.
- **Future application:** Keep pagination values parameterized and keep sorting deterministic. Test the maximum-page-size behavior directly, rather than relying only on controller logic.

**Source citation**
- Source document: `.memory/reference/lessons/stable-pagination-sql.md`
- Name: `stable-pagination-sql.md`
- Classification: internal
- Project: `proj-lessons`
- Chunk index: 0
- Retrieval score: 0.95 (tfidf-cosine)

**Caveats**
- The retrieval tool returned no lesson ID, title field, URL, version, or date. The citation above is all the provenance it supplied.
- The planner agent took the lesson text from the retrieval result. It did not open the file itself.
- Project memory's `decision-004` describes the same pagination approach. Its review date hasn't expired, but the planner read only the index, not the entry.
- Per the repository-authority lesson, the current code hasn't been checked for `MAX_PAGE_SIZE` or the parameterized LIMIT/OFFSET DAO overload. I can launch a reviewer to confirm that if you want.