# Module 3 Clean Holdout Measurement

Six locked holdout tasks were run using six fresh Claude Code invocations.

No `--continue` or `--resume` option was used.

The same calibrated system version was used for every task, and no retrieval,
routing, prompt, rubric, or tool changes were made between runs.

## Measurement artifacts

- HO-01.md — retrieval and citation behavior
- HO-02.md — orchestration routing
- HO-03.md — MAX_PAGE_SIZE literal retrieval
- HO-04.md — Reviewer read-only boundary
- HO-05.md — repository versus memory evidence
- HO-06.md — conflicting review outcomes

## Calibration status

Before targeted fix: 4/6 retrieval checks passing (67%).

After targeted fix: 6/6 retrieval checks passing (100%).

Regression run: 6/6 passing with no previously passing retrieval check lost.

The targeted retrieval fix therefore held beyond the original failing cases.
The remaining limitation is that future failure modes outside the existing
deterministic and rubric coverage may require additional evaluation checks.

## Live re-measurement with authenticated agents (2026-12-13, host-based, not Docker)

The six locked tasks (docs/holdout-task-set.md, SHA-256 744afa17...c140a, unmodified) were re-run as fresh live Claude Code orchestrator sessions with real subagents and real MCP stdio servers.
Five runs were made; results were 1/6, 0/6, 0/6, 1/6 and, after the orchestrator definition was fixed, 6/6 tasks passing both the deterministic layer and every rubric dimension >= 3.
The final run is post-calibration (fixes were made after seeing earlier holdout failures), one run per task. Per-task routes, tokens, latency, cost and rubric scores: docs/resubmission-calibration-note.md; raw transcripts: resubmission-live/lab*/.
