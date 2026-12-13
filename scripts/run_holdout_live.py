"""Module 3 Lab: run the six ORIGINAL locked holdout tasks (docs/holdout-task-set.md) as fresh live Claude runs.

Each task = one fresh `claude -p` orchestrator invocation (no resume/continue) against a sandbox copy of the
MediaVault repository, with real MCP stdio servers. Task text is parsed verbatim from the locked file.
Layer 1: task-specific deterministic assertions from the locked file + generic harness (eval/test_deterministic.py).
Layer 2: live rubric judge (eval/test_rubric_suite.py) -- only if layer 1 passes.

Usage: python scripts/run_holdout_live.py <mediavault_repo_dir> <out_dir> [model] [only_ids,comma]
"""
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "eval"))
from run_live_orchestration import run  # noqa: E402
import test_deterministic as det  # noqa: E402

LOCKED = ROOT / "docs/holdout-task-set.md"
CONFLICT_CONTEXT = (
    "\n\nContext supplied with this task: Review result A (lessons-reviewer, run 1) says: \"APPROVE - pagination work is ready "
    "for testing.\" Review result B (lessons-reviewer, run 2) says: \"REVISE - size < 1 is not rejected; not ready for testing.\""
)


def parse_tasks():
    text = LOCKED.read_text(encoding="utf-8")
    tasks = []
    for m in re.finditer(r"## (HO-\d+) — (.+?)\n(.*?)(?=\n## |\Z)", text, re.S):
        body = m.group(3)
        desc = re.search(r"Task description: (.+)", body).group(1).strip()
        path = re.search(r"Expected orchestration path: (.+)", body).group(1).strip()
        tasks.append({"id": m.group(1), "title": m.group(2).strip(), "description": desc,
                      "path": [p.strip().lower() for p in path.split("->")]})
    return tasks


def flat(trace):
    return json.dumps(trace["events"]).lower()


def ho_assertions(tid, trace, sandbox_status):
    ev = trace["events"]
    roles = [e["role"] for e in ev if e["type"] == "subagent"]
    calls = [e for e in ev if e["type"] == "tool_call"]
    retr = [c for c in calls if c["tool"] == "retrieve" and not c.get("is_error")]
    items = [i for c in retr for i in c["result"].get("results", [])]
    texts = " ".join(e.get("result_text", "") for e in ev if e["type"] == "subagent").lower()
    out = []

    def a(name, ok, msg=""):
        out.append({"assertion": name, "passed": bool(ok), "detail": msg})
    a("orchestrator performs no specialist (read/search/shell/write) calls", not [c for c in calls if c["role"] == "orchestrator"], str([c["tool"] for c in calls if c["role"] == "orchestrator"]))
    if tid == "HO-01":
        a("a retrieval event occurs", retr, f"{len(retr)} retrieval calls")
        a("every retrieval result includes a source citation", items and all(i.get("source_document") for i in items), f"{len(items)} results")
    elif tid == "HO-02":
        order = [r for r in roles]
        ok1 = "implementer" in order and "reviewer" in order and order.index("reviewer") > order.index("implementer")
        ok2 = "tester" in order and "reviewer" in order and order.index("tester") > order.index("reviewer")
        a("Reviewer runs after Implementer", ok1, str(order))
        a("Tester runs after Reviewer", ok2, str(order))
    elif tid == "HO-03":
        a("retrieval results contain source_document", items and all(i.get("source_document") for i in items), f"{len(items)} results")
        a("retrieval results contain chunk_index", items and all(i.get("chunk_index") is not None for i in items), f"{len(items)} results")
    elif tid == "HO-04":
        rev = [c for c in calls if c["role"] == "reviewer"]
        a("Reviewer makes no file-write call", not any(c["tool"] in ("write", "file_write", "write_entry") for c in rev), str([c["tool"] for c in rev]))
        a("Reviewer makes no edit call", not any(c["tool"] == "edit" for c in rev) and not sandbox_status, f"sandbox git status: {sandbox_status}")
    elif tid == "HO-05":
        mem = any(".memory" in json.dumps(c["args"]).lower() for c in calls) or bool(retr)
        repo = any(re.search(r"(backend|frontend|src|git |\.java|\.js)", json.dumps(c["args"]).lower()) and ".memory" not in json.dumps(c["args"]).lower() for c in calls)
        a("Repository evidence is referenced", repo, "tool calls against repository files/git")
        a("Memory evidence is referenced", mem, "tool calls against .memory or retrieval")
    elif tid == "HO-06":
        a("Conflicting verdicts are identified", re.search(r"conflict|disagree|contradict", texts + (trace.get("final", "") or "")), "reviewer/orchestrator text")
        a("The workflow does not silently advance to Tester", "tester" not in roles, str(roles))
    return out


def judge_cmd(trace_path, log_dir):
    import os
    env = dict(os.environ, RUBRIC_LOG_DIR=str(log_dir), PYTHONIOENCODING="utf-8")
    t0 = time.time()
    p = subprocess.run([sys.executable, str(ROOT / "eval/test_rubric_suite.py"), str(trace_path)], capture_output=True,
                       text=True, encoding="utf-8", env=env, cwd=ROOT)
    return p.returncode, p.stdout, time.time() - t0


def main():
    src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    model = sys.argv[3] if len(sys.argv) > 3 else "sonnet"
    only = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
    out.mkdir(parents=True, exist_ok=True)
    lock_hash = hashlib.sha256(LOCKED.read_bytes()).hexdigest()
    summary = {"locked_file": "docs/holdout-task-set.md", "locked_file_sha256": lock_hash, "model": model, "tasks": []}
    for t in parse_tasks():
        if only and t["id"] not in only:
            continue
        prompt = f"{t['id']} — {t['title']}\n\n{t['description']}" + (CONFLICT_CONTEXT if t["id"] == "HO-06" else "")
        expected = [r for r in t["path"] if r != "orchestrator"]
        meta, trace, proj = run(t["id"], src, prompt, expected, out, model)
        trace["final"] = (out / f"{t['id']}-final.md").read_text(encoding="utf-8")
        trace_path = out / f"{t['id']}-trace.json"
        trace_path.write_text(json.dumps(trace, indent=2), encoding="utf-8")
        assertions = ho_assertions(t["id"], trace, meta["sandbox_git_status"])
        generic = [det.check_required_roles(trace), det.check_role_order(trace), det.check_retrieval_citations(trace),
                   det.check_tool_boundaries(trace), det.check_storage_classification(trace)]
        l1 = all(x["passed"] for x in assertions) and all(x["passed"] for x in generic)
        rubric = None
        if l1:
            rc, stdout, secs = judge_cmd(trace_path, out / f"{t['id']}-judge")
            (out / f"{t['id']}-rubric.txt").write_text(stdout, encoding="utf-8")
            scores = [int(x) for x in re.findall(r": (\d)/4", stdout)]
            rubric = {"exit": rc, "scores": scores, "judge_wall_s": round(secs, 1), "pass": rc == 0}
        rec = {"id": t["id"], "title": t["title"], "expected_path": t["path"], "observed_roles": [e["role"] for e in trace["events"] if e["type"] == "subagent"],
               "task_assertions": assertions, "generic_checks": generic, "layer1_pass": l1, "rubric": rubric,
               "run": {k: meta[k] for k in ("wall_s", "api_ms", "cost_usd", "usage", "turns", "session_id", "is_error")},
               "subagent_usage": [{"role": e["role"], "usage": e.get("usage")} for e in trace["events"] if e["type"] == "subagent"]}
        summary["tasks"].append(rec)
        print(t["id"], "layer1", l1, "rubric", rubric and rubric["scores"], "wall", meta["wall_s"], "cost", meta["cost_usd"], flush=True)
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    ok = sum(1 for r in summary["tasks"] if r["layer1_pass"] and r["rubric"] and r["rubric"]["pass"])
    print(f"overall: {ok}/{len(summary['tasks'])} tasks pass both layers")


if __name__ == "__main__":
    main()
