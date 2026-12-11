# Module 3 lab and 3.3: calibration and two-layer evidence

Historical locked task set: docs/holdout-task-set.md. The six historical responses remain unchanged. The original before/after retrieval reports record 4/6 then 6/6. The new automated script reads the original six retrieval test definitions and runs the current retrieval implementation; it records cases, expected/actual outputs, thresholds, citations, classifications, fixture hash and prior evidence hashes. It detects a regression on any previously passing case.

The original holdout reports are replayed separately for evidence completeness. A written description of routing is not proof of execution; a cited file is not a recorded MCP call. Missing raw events are marked incomplete instead of converted to synthetic passing transcripts. This is not a fresh six-agent holdout run.

The corrected two-layer harness rejects empty, malformed or missing-evidence transcripts, runs its rubric only after deterministic checks pass, validates score/justification and requires each dimension to pass. Fixture-judge integration tests exercise the control flow without model credentials and clearly label fixture scores. The real MCP subprocess workflow supplies genuine deterministic evidence; an authenticated Claude rubric run remains NOT RUN.

Commands:
- python scripts/run_calibration_replay.py
- python -m pytest eval/test_resubmission.py eval/test_rubric_integration.py -v
- python scripts/run_lessons_mcp_evidence.py
- python eval/test_deterministic.py resubmission-evidence/mcp/workflow-trace.json
- python eval/test_rubric_suite.py resubmission-evidence/mcp/workflow-trace.json (requires authenticated model runtime)

Use the GitHub Actions evidence archive for fresh output. The historical reports and existing rubric are retained for grading context.