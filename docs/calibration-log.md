# Module 3 Calibration Log

## Calibration Cycle — November 3, 2026

Failure mode: retrieval fallback misclassification.

Development task: evaluate the MediaVault Lessons Learned retrieval system
against the fixed ground-truth set.

Before fix: the retrieval keyword detector treated ordinary uppercase terms
such as JSON and HTTP as literal identifiers. The system scored 4/6, or 67%,
below the required 80% floor.

Detection: the deterministic retrieval evaluation showed that Q2 and Q5 found
the expected documents through the wrong retrieval path.

Root cause: the keyword pattern was too broad.

Fix layer: tool / retrieval configuration.

Targeted fix: keyword fallback was limited to code-like identifiers containing
an underscore or digit. Ordinary terms such as JSON and HTTP now use semantic
retrieval, while MAX_PAGE_SIZE still uses keyword fallback.

After fix: the same unchanged ground-truth set scored 6/6, or 100%.

Before-fix evidence:
docs/module3-lab-evidence/before-fix.md

After-fix evidence:
docs/module3-lab-evidence/after-fix.md

Regression evidence:
docs/module3-lab-evidence/regression-results.md

Remaining limitation: the harness evaluates the failure modes currently covered
by its checks. New failure modes may require additional checks.

## Calibration Cycle 2 — December 13, 2026 (live agents, original locked holdout)

Failure mode: routing misfire / over-broad tool grant in the live orchestrator.

Before fix (live run 1): 1/6 holdout tasks passed both layers. The orchestrator had direct Read/Grep/Bash and either did the specialist work itself (HO-02, HO-05, HO-06: zero subagents) or skipped the Reviewer (HO-01, HO-03).

Detection: deterministic role-order/required-role checks and the new assertion that the orchestrator makes no specialist calls.

Root causes (found over four iterations, each preserved under resubmission-live/lab-run*): (1) orchestrator had specialist tools; (2) `--tools Agent` also stripped subagent tools; (3) routing rules in prose were ignored; (4) the policy supplied via --append-system-prompt was not applied to an `--agent` session.

Fix layer: agent definition. `.claude/agents/lessons-orchestrator.md` has only `Agent(lessons-planner, lessons-implementer, lessons-reviewer, lessons-tester)` and a four-class routing table in its body.

After fix: 6/6 tasks pass both layers, all rubric dimensions >= 3 (docs/resubmission-calibration-note.md). Regression: previously passing HO-04 still passes; 47 unit tests pass.

Caveat: fixes were made after observing these holdout failures; the final run is post-calibration, one run per task, not a clean unseen holdout. Locked task definitions were not edited. Host-based runs, not Docker.
