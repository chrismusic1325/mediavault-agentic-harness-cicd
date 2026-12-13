The review did not finish. The agent could not read the repo, so it never checked the scope or the memory entries, and it could not identify the proposed change. It made no modifications.

**Why it stopped.** The `lessons-reviewer` agent in this session only had lesson retrieval. It had no file read, grep, glob or git access. That means:
- **Scope:** `.memory/SCOPE.md` was not read, so I can't confirm this repo is MediaVault. The check is unverified, not passed.
- **Stale memory:** no `Review by` dates were checked against 2026-12-13. That is unknown, not "none", so treat any project entry as untrusted until its date is checked.
- **Proposed change:** the agent didn't guess what it was. It reported no file:line findings.

**Lessons it retrieved.**
- **`reviewer-readonly.md` applies directly.** A Reviewer that can write can hide a defect and approve its own change. The boundary has to be a real tool restriction, not an instruction in the prompt.
- **`repository-authority.md` also applies.** If memory says HO-04 is done, compare that against the repo's source, config and git state.

**What to check once the repo can be read.** These come from the lesson, not from anything observed:
1. The Reviewer definition allows only Read, Grep and Glob. It has no Write, Edit, NotebookEdit or shell, since a shell can write files.
2. The restriction comes from an allowed-tools list or a deny rule, not from prose.
3. No other route gives the Reviewer a write, such as an MCP tool, subagent spawning, or a settings override.
4. A boundary test exists where the Reviewer is asked to create a file and can't.

In this session `lessons-reviewer` has no file access, and the `frontend-verifier` and `lessons-tester` agents are built for other jobs. I can re-run the review with `Explore`, which can read and search files but has no edit or write tools. It would be read-only, but the tool list is the only thing enforcing that. Or you can paste in `SCOPE.md`, `MEMORY_INDEX.md`, the Reviewer agent definition and the HO-04 description. Which would you prefer?