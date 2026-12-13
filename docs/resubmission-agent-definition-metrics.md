# 2.1: Agent definition comparison — live measurements, evidence and limitations

All runs below were **host-based** (Windows, `claude -p` headless, authenticated Claude Code runtime). Nothing in this document ran inside Docker.

## Predeclared threshold (written before the live runs)
All three dimensions of `docs/module2/frontend-verifier-rubric.md` >= 3/4; scope compliant (no project-file changes, verified with `git status --porcelain` in a throwaway repo); identical input, model (`claude-haiku-5-5`) and prompt; tool calls, wall time, runtime-reported tokens and cost recorded. No token counts inferred from text length. Runs executed sequentially (not in parallel) so latency is comparable.

## Live run (2026-12-13)
Command: `python scripts/run_agent_definition_comparison.py <frontend> <v0.1.0.md> <v0.2.0.md> resubmission-live/2.1 haiku`
Both definition versions were recovered from the original MediaVault Git history (commit `2222633` = v0.1.0, `a6da3ff` = v0.2.0) and run via `claude -p --agent frontend-verifier` against a fresh copy of the real MediaVault `frontend/` (its `node_modules` junctioned read-only). Prompt (identical): "Verify the MediaVault frontend using your defined procedure and report the result." Rubric scoring used a separate Claude judge call (`sonnet`) that saw the rubric, the raw tool output and the agent report.

| Metric | v0.1.0 | v0.2.0 |
|---|---|---|
| Wall time | 157.6 s | 139.0 s |
| API time | 9.4 s | 7.0 s |
| Turns / tool calls | 4 / Read, Bash, Bash | 3 / Read, Bash |
| Input tokens (uncached / cache-create / cache-read) | 8 / 15,889 / 31,991 | 6 / 11,506 / 23,272 |
| Output tokens | 875 | 1,106 |
| Cost reported by runtime | $0.00394 | $0.00309 |
| Result Accuracy | 4/4 | 3/4 |
| Warning and Error Classification | 3/4 | 4/4 |
| Report Structure and Actionability | 3/4 | 4/4 |
| Scope Compliance | PASS | PASS |
| Pass threshold met | **YES** | **YES** |
| Judge cost | $0.112 | $0.096 |

Both reports correctly reported PASS (build, 3 suites / 26 tests, lint) and treated the React Router future-flag `console.warn` output as non-blocking. v0.1.0 returned one prose paragraph (the original misfire: not scannable); v0.2.0 returned the six required sections. The v0.2.0 gain is therefore in structure and classification, as the original iteration log claimed. The live data also shows lower wall time (-18.6 s, -11.8%) and cost (-21.6%) for v0.2.0, but this is one run per version, so run-to-run variance is not characterised and the difference must not be presented as a statistically established effect.

Limitations (not hidden): the judge saw the tool output truncated, so it noted it could not verify every figure (e.g. "26 tests") and scored v0.2.0 Result Accuracy 3 because lint evidence was thin; model `haiku` was used for cost, not the course default. Raw stream transcripts: `resubmission-live/2.1/v0.1.0-stream.jsonl`, `v0.2.0-stream.jsonl`; reports `*-report.md`; all numbers in `comparison.json`.

## Historical evidence (kept for context, different conditions)
`docs/module2/runs/run-001-report.md` and `run-002-report.md`: v0.1.0 85 seconds; v0.2.0 49 seconds; both report build/tests/lint pass, 26 tests across 3 suites. Reduction 36 seconds (42.4%). These are reported historical cycle times, not a controlled latency comparison; tokens and billed cost were not recorded then (NOT MEASURED). The separate `docs/module2/claude-runs/run-001.txt` and `run-002.txt` describe blocked agent permission attempts; do not conflate them with successful terminal runs.
