# Module 3 lab and 3.3: calibration and two-layer evidence

Everything under "Live" ran on the Windows host with the authenticated Claude Code runtime (`claude-sonnet-5-5`) — **not** in Docker. Docker/CI evidence (deterministic tests, retrieval calibration replay, MCP subprocess run, audit) is separate and listed under "Deterministic".

## 3.3 Two-layer evaluation harness — live result
Layer 1 (deterministic, `eval/test_deterministic.py`) gates Layer 2 (rubric judge, `eval/test_rubric_suite.py`, one `claude -p` call per dimension). Input: the real workflow trace from the live 3.1 run (`resubmission-live/3.1/wf31-trace.json`, built from the actual stream-json events).

| Run | Layer 1 | Rubric (Correctness / Task Adherence / Groundedness / Review Quality) | Result |
|---|---|---|---|
| Run 1 (`resubmission-live/3.3/rubric-wf31-run1-FAIL-trace-missing-subagent-reports.txt`) | 5/5 | 4 / 4 / 4 / **2** | **FAIL** (aggregate 3.50) |
| Run 2 (`rubric-wf31.txt`, corrected trace) | 5/5 | 4 / 4 / 4 / 3 | **PASS** (aggregate 3.75), every criterion >= 3 |

Run 1 failed for a real reason: my trace builder recorded only the async "agent launched" metadata for each subagent, so the judge saw no reviewer verdict and scored Review Quality 2 ("no verdict, no issue list"). Root cause was in the trace capture, not the workflow: subagent reports and per-subagent usage arrive as `task_notification` events. `scripts/run_live_orchestration.py` now reads them; the trace was regenerated from the **same recorded stream** (no rerun, nothing re-scored by hand) and re-judged. Judge cost: run 1 $0.551 (4 calls, 35.8 s), run 2 $0.308 (4 calls, 30.4 s); raw judge envelopes in `judge-wf31-run1/`, `judge-wf31/`.
Harness fixes made while running it on Windows (`eval/test_rubric_suite.py`): resolve `claude` with `shutil.which`; send the prompt on stdin (argument exceeded the Windows command-line limit); UTF-8 stdout; optional `RUBRIC_LOG_DIR` to persist judge envelopes. Unit tests still pass (`python -m pytest eval` = 47 passed).

## Module 3 Lab — calibration cycle on the original locked holdout tasks
Locked file `docs/holdout-task-set.md` is unchanged (SHA-256 `744afa1773c1e297db50e5b2b7b8a672bf34b4465beb41519150fecb159c140a`); task text is parsed verbatim by `scripts/run_holdout_live.py`. Each of the six tasks is a fresh `claude -p` invocation (no resume/continue) in a sandbox copy of the real MediaVault repository, with real MCP stdio servers; a task passes only if task-specific deterministic assertions + the generic five checks pass (Layer 1) **and** all four rubric dimensions are >= 3 (Layer 2). The only addition to the locked HO-06 text is the two conflicting review verdicts it presupposes ("A: APPROVE ... ready"; "B: REVISE - size < 1 not rejected").

| Run | Layer-1+2 passes | What the evidence showed | Evidence dir (`resubmission-live/`) |
|---|---|---|---|
| 1 (baseline) | 1/6 | HO-01/03 stopped after planner; HO-02/05/06 had **no subagent at all**: the orchestrator did the work with its own Read/Grep/Bash (over-broad grant, introduced when I removed the tool restriction to get past the permission problem) | `lab-run1-before-fix` |
| 2 | 0/6 | Fix attempt `--tools Agent` was wrong: it also removed Read from the subagents (HO-04 reviewer could not read files -> Review Quality 1) and does not cover MCP tools; orchestrator invoked built-in agents (`general-purpose`, `Explore`) | `lab-run2-tools-flag-regression` |
| 3 | 0/6 | Proper fix: dedicated `lessons-orchestrator` agent (`tools: Agent(lessons-planner, ...)`). Delegation now happens, but routing is inconsistent (HO-06 routed to implementer; HO-01/03/05 skip reviewer) | `lab-run3-delegation-only-routing-drift` |
| 4 | 1/6 | Routing decision table added with `--append-system-prompt`; it had no effect (no `ROUTE:` output) | `lab-run4-policy-not-in-agent-body` |
| 5 (final) | **6/6** | Same decision table placed in the agent definition body (`.claude/agents/lessons-orchestrator.md`) | `lab` |

Failure mode: routing misfire / over-broad tool grant. Detection: deterministic role-order and "orchestrator performs no specialist calls" assertions. Fix layer: agent definition (orchestrator tools + routing policy). Regression: HO-04 (the one task that passed before the fix) passed again in run 5; the retrieval calibration (6/6 replay) and 47 unit tests are untouched.

**Honesty note on "holdout":** the fixes in runs 2-5 were made after looking at holdout failures, so run 5 is a *post-calibration* measurement on tasks the orchestrator configuration was tuned against, not a clean unseen holdout; the locked task definitions themselves were never edited. Only one successful run per task exists; given the routing variance seen in runs 1-4, 6/6 is not evidence of reliability across repeats.

### Final run (run 5) — tokens, latency, cost, rubric
`resubmission-live/lab/RESULTS-table.md` (also `summary.json`; raw `HO-0N-stream.jsonl`, `-trace.json`, `-sandbox.diff`, `-rubric.txt`, `-judge/`):

| Task | Observed route | Wall s | Orchestrator tokens (in incl. cache / out) | Subagent tokens (sum) | Cost USD | Rubric (4 dims) |
|---|---|---|---|---|---|---|
| HO-01 | planner -> reviewer | 94.5 | 12,104 / 1,149 | 36,875 | $0.246 | 4, 3, 4, 4 |
| HO-02 | planner -> implementer -> reviewer -> tester | 204.8 | 20,282 / 876 | 110,096 | $0.641 | 3, 3, 4, 3 |
| HO-03 | planner -> reviewer | 49.5 | 9,673 / 770 | 18,902 | $0.115 | 4, 4, 4, 4 |
| HO-04 | reviewer | 37.7 | 6,978 / 709 | 16,036 | $0.089 | 3, 4, 4, 3 |
| HO-05 | planner -> reviewer | 85.1 | 11,913 / 822 | 34,561 | $0.213 | 4, 4, 4, 3 |
| HO-06 | reviewer | 35.6 | 11,502 / 1,387 | 13,018 | $0.079 | 3, 3, 4, 4 |
| **Total** | | | | | **$1.382** | all >= 3 |

Costs of runs 1-4 (all preserved): $0.859, $0.685, $0.738, $0.515. Limitations: no Java/Maven on the host, so HO-02's tester could only verify statically (its report says what ran and what did not); sandbox diffs for the five read-only tasks are empty.

## Deterministic (unchanged, Docker/CI)
Historical retrieval reports 4/6 then 6/6 (`docs/module3-lab-evidence/`), automatic replay `python scripts/run_calibration_replay.py`, `python -m pytest eval/test_resubmission.py eval/test_rubric_integration.py -v`, real MCP subprocess driver `python scripts/run_lessons_mcp_evidence.py`. A cited file is not a recorded MCP call; the live runs above are the first authenticated model runs against these servers.
