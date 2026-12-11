#!/usr/bin/env python3
"""Check actual gate names and unconditional execution; fail closed."""
from pathlib import Path
import yaml

def inspect(workflow):
    jobs = workflow.get("jobs", {})
    required = {"change-type-check", "policy-gate", "governed-file-gate", "eval-gate", "pipeline-integrity"}
    problems = []
    for name in sorted(required):
        job = jobs.get(name)
        if not isinstance(job, dict):
            problems.append("missing gate: " + name)
            continue
        if job.get("continue-on-error") or job.get("if"):
            problems.append("gate may be bypassed: " + name)
        if any(s.get("continue-on-error") for s in job.get("steps", [])):
            problems.append("gate step may ignore failure: " + name)
    audit = jobs.get("audit-trail", {})
    if "always()" not in str(audit.get("if", "")):
        problems.append("audit must always run")
    if not required.issubset(set(audit.get("needs", []))):
        problems.append("audit must depend on all gates")
    if not any("classify_changes.py" in str(s.get("run", "")) for s in jobs.get("change-type-check", {}).get("steps", [])):
        problems.append("classifier script not invoked")
    if not any("pytest" in str(s.get("run", "")) for s in jobs.get("eval-gate", {}).get("steps", [])):
        problems.append("eval tests not invoked")
    return problems

if __name__ == "__main__":
    problems = inspect(yaml.safe_load(Path(".github/workflows/ci.yml").read_text()))
    print("\n".join(problems) if problems else "Pipeline integrity check passed")
    raise SystemExit(bool(problems))
