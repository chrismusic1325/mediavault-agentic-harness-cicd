I retrieved the lesson, but I couldn't confirm its cited source file in this repository.

**Lesson: "Stable and Bounded SQL Pagination"** (`stable-pagination-sql.md`, top retrieval result, score 0.95)
- **What happened:** Pagination needed deterministic ordering and protection from excessively large page sizes.
- **What was learned:** Use parameterized `LIMIT ? OFFSET ?` and cap the requested page size with `MAX_PAGE_SIZE = 100`. Compute large offsets safely. Use `id` as a secondary deterministic sort key when the primary sort field isn't unique.
- **Future application:** Keep pagination values parameterized and keep sorting deterministic. Test the maximum-page-size behavior directly instead of relying only on controller logic.

**Citation, as the retrieval tool returned it**
- **Source document:** `.memory/reference/lessons/stable-pagination-sql.md`
- **Chunk:** 0
- **Method:** `tfidf-cosine`
- **Classification:** internal
- **Project:** `proj-lessons`
- **Access:** not denied. The tool returned no id field and no access or permission metadata.

**Validation problem:** I tried to read `.memory/reference/lessons/stable-pagination-sql.md` and it doesn't exist. A glob of `.memory` for "pagination" files found only the two project-memory entries, `pagination-open-questions.md` and `pagination-continuation.md`.

So the retrieved text and its citation come from the retrieval service, not from a file I could check here. The `proj-lessons` project label also differs from this repo's MediaVault scope. Treat the citation as unverified until someone confirms where that store lives.

The lesson's content matches `decisions/decision-004.md` in the project memory index: parameterized LIMIT/OFFSET, maximum page size 100, and `id` tie-breaking. I didn't open that file, so I haven't compared the two beyond the index summary. It is a local, in-repo source you could cite instead; its review date is 2027-01-29, so it's still current.