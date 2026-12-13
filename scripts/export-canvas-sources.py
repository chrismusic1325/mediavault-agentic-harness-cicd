from pathlib import Path
import shutil, json
out=Path("canvas-source-files")
out.mkdir(exist_ok=True)
sets={
"harness": [".claude/agents/*.md", "CLAUDE.md", ".memory/project/decisions/*.md", ".memory/knowledge/*.md", ".memory/reference/lessons/*.md", ".memory/reference/REFERENCE_INDEX.md", "reference_memory_index.md", "docs/memory-architecture.md", "docs/module2/module2-3-memory-iteration-log.md", "docs/module2/2.3-evidence/*.txt", "docs/module2/frontend-verifier*.md", "docs/resubmission-agent-definition-metrics.md", "docs/lab/task*/*.md", "docs/orchestration-diagram.md", "docs/routing-and-tool-grant-map.md", "docs/module3/module3-1-iteration-log.md", "docs/module3/tool-boundary-denial.txt", "docs/retrieval-ground-truth.md", "docs/retrieval-validation-results.md", "docs/lessons-routing-and-tool-grant-map.md", "docs/module3-2-final-report.md", "docs/resubmission-mcp-registration.md", "docs/holdout-task-set.md", "docs/calibration-log.md", "docs/module3-lab-evidence/*.md", "docs/module3-lab-evidence/holdout/*.md", "docs/resubmission-calibration-note.md", "eval/test_deterministic.py", "eval/test_rubric_suite.py", "eval/rubric.json", "eval/test_resubmission.py", "eval/test_rubric_integration.py", "eval/test_policy.py", "eval/red-team*.md", "docs/governance-policy.md", "scripts/run-agent.sh", "scripts/run-agent.ps1", "mcp-servers/*/allow-list.json", "mcp/retrieval/server.py", "mcp/storage/server.py", "mcp/retrieval/run_ground_truth.py", "mcp/lessons_stdio.py", "scripts/run_lessons_mcp_evidence.py", "scripts/run_calibration_replay.py", "scripts/run_live_orchestration.py", "scripts/run_holdout_live.py", "docs/ci-step-design.md", ".github/workflows/ci.yml", "scripts/check-pipeline-integrity.py", "scripts/classify_changes.py", "scripts/build-audit-trail.py", "docs/step-classification.md", "docs/adr/ADR-*.md", "docs/module3/run-1-planner.txt", "docs/module3/run-2-reviewer.txt", "resubmission-live/2.1/comparison.json", "resubmission-live/2.1/*-report.md", "resubmission-live/3.1/wf31-trace.json", "resubmission-live/3.1/wf31-meta.json", "resubmission-live/3.1/wf31-final.md", "resubmission-live/3.1/wf31-sandbox.diff", "resubmission-live/3.3/rubric-*.txt", "resubmission-live/lab/summary.json", "resubmission-live/lab/HO-*-trace.json", "resubmission-live/lab/HO-*-final.md", "resubmission-live/lab/RESULTS-table.md", "resubmission-live/lab-run*/summary.json"],
"target": ["session_tasks.md", "Dockerfile", "setup.md"],
"course": ["module_1/resubmission/live/evidence/summary.json", "module_1/resubmission/live/evidence/session-a-independent-test-run.txt", "module_1/resubmission/live/evidence/*.diff", "module_1/resubmission/README.md"]
}
roots={"harness":Path("."),"target":Path("target-source"),"course":Path("course-source")}
missing=[]
for name,patterns in sets.items():
    root=roots[name]
    for pat in patterns:
        paths=[p for p in root.glob(pat) if p.is_file()]
        if not paths: missing.append(name+"/"+pat)
        for p in paths:
            dest=out/name/p.relative_to(root)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,dest)
(out/"missing-patterns.json").write_text(json.dumps(missing,indent=2))
print("Exported",sum(p.is_file() for p in out.rglob("*")),"files; missing:",missing)
