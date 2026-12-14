#!/usr/bin/env python3
"""Check actual gate names and unconditional execution; fail closed."""
from pathlib import Path
import yaml
import argparse, json

def inspect(workflow):
    jobs = workflow.get("jobs", {})
    required = {"change-type-check", "policy-gate", "governed-file-gate", "eval-gate", "pipeline-integrity"}
    problems = []
    for name in sorted(required):
        job = jobs.get(name)
        if not isinstance(job, dict):
            problems.append("missing gate: " + name)
            continue
        if job.get("continue-on-error") or (name != "eval-gate" and job.get("if")):
            problems.append("gate may be bypassed: " + name)
        if any(s.get("continue-on-error") for s in job.get("steps", [])):
            problems.append("gate step may ignore failure: " + name)
    if jobs.get("eval-gate", {}).get("if") != "needs.change-type-check.outputs.requires-governed-check == 'true'":
        problems.append("evaluation condition does not match classifier")
    audit = jobs.get("audit-trail", {})
    if "always()" not in str(audit.get("if", "")):
        problems.append("audit must always run")
    if not required.issubset(set(audit.get("needs", []))):
        problems.append("audit must depend on all gates")
    if not any("classify_changes.py" in str(s.get("run", "")) for s in jobs.get("change-type-check", {}).get("steps", [])):
        problems.append("classifier script not invoked")
    if not any("pytest" in str(s.get("run", "")) for s in jobs.get("eval-gate", {}).get("steps", [])):
        problems.append("eval tests not invoked")
    integrity = jobs.get("pipeline-integrity", {})
    if integrity.get("needs"):
        problems.append("integrity must run independently")
    if not any(s.get("uses", "").startswith("actions/upload-artifact") and s.get("if") == "always()" and s.get("with", {}).get("name") == "pipeline-integrity-report" for s in integrity.get("steps", [])):
        problems.append("missing always-uploaded integrity report")
    return problems

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--report")
    ap.add_argument("--workflow", default=".github/workflows/ci.yml")
    args = ap.parse_args()
    try:
        problems = inspect(yaml.safe_load(Path(args.workflow).read_text()))
    except Exception as exc:
        problems = [f"invalid workflow: {exc}"]
    if args.report:
        p = Path(args.report); p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"exitcode": int(bool(problems)), "passed": not problems, "problems": problems}, indent=2))
    print("\n".join(problems) if problems else "Pipeline integrity check passed")
    raise SystemExit(bool(problems))
