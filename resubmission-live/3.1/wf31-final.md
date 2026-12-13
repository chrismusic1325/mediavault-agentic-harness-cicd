`paginate(items, page, size)` is added and exported in `src/tasks.js`. `node --test tests/*.test.js` passes with 12 of 12 tests and 0 failures. The changes are uncommitted in the working tree.

**Route:** planner, then implementer, then reviewer, then tester. Each step ran after the previous one finished.

**1. Prior lessons (planner, project `proj-lessons`, all internal, nothing withheld)**
- `pagination-validation.md`: zero-based page, reject `page < 0` and `size < 1`.
- `stable-pagination-sql.md`: cap page size with `MAX_PAGE_SIZE = 100` and test the maximum.
- `pagination-contract.md`: preserve the existing plain-array behavior.
- `controller-http-testing.md`: assert the observable error, not just that something failed.
- `repository-authority.md`: trust the current repo over what a lesson claims.
- `reviewer-readonly.md` also came back but isn't relevant here.

These lessons describe a controller/DAO/HTTP 400 setup, but this is a plain JS module that throws `RangeError`. Only the rules carry over.

**2. Implementation**
- **Function:** `paginate(items, page = 0, size = 10)` takes a zero-based page. It validates both arguments before slicing and throws `RangeError` for a non-integer or negative page, or a size that isn't an integer in 1..100.
- **Cap:** sizes above 100 are rejected, not clamped. I read your "maximum size 100" together with "throw for size not in 1..100" that way.
- **Past the end:** a page past the end returns `[]`.
- **Extras:** `MAX_PAGE_SIZE = 100` is also exported, which you didn't ask for. `getTasks` and the existing tests are untouched.
- **Tests:** the new tests in `tests/tasks.test.js` cover default, middle, last-partial and past-end pages, an empty array, size 100 accepted and 101 rejected. They also check `RangeError` for each bad page (`-1`, `1.5`, `"1"`, `NaN`, `null`) and bad size (`0`, `-5`, `2.5`, `"10"`, `NaN`, `101`).
- **Lesson recorded:** the implementer stored one internal lesson through the storage tool, "Pagination helpers: validate strictly and test boundaries" (`proj-lessons`, type `lesson`, entry id `d37681d0-1233-4ece-b5d9-a3936a557acd`).

**3. Review:** the reviewer was read-only and approved with no defects. It found the change compliant with the lessons that apply to a plain function. It noted `paginate` doesn't validate that `items` is an array, which is outside your spec.

**4. Verification:** the tester ran `node --test tests/*.test.js`. Of the 12 tests, 10 are the new `paginate` tests and 2 are the existing task-data tests.

**Final status:** complete and verified.