"""Run ONE real orchestrated Claude Code workflow (orchestrator + subagents + real MCP stdio servers).

Builds a workflow trace (format consumed by eval/test_deterministic.py) from the actual stream-json events
and records tokens / latency / cost reported by the Claude runtime. No synthetic events.

Usage: python scripts/run_live_orchestration.py --id ID --project DIR --prompt-file F --expected planner,reviewer --out OUT [--model sonnet]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROLE = {"lessons-planner": "planner", "lessons-implementer": "implementer", "lessons-reviewer": "reviewer",
        "lessons-tester": "tester", "lessons-auditor": "lessons-auditor"}
SYSTEM = """You are the MediaVault ORCHESTRATOR. You only delegate, with the Agent tool, to lessons-planner (read-only; retrieves
prior lessons via MCP), lessons-implementer (only role that edits files / writes lessons), lessons-reviewer (read-only
independent review; may retrieve lessons) and lessons-tester (read-only verification). Never answer from your own knowledge.
First classify the task into exactly one class and state "ROUTE: <roles>" before delegating:
 CLASS A  retrieval / lookup / analysis / "determine what to trust" (no change requested):  ROUTE planner -> reviewer. Both are mandatory; a planner result is never final until lessons-reviewer has independently checked it.
 CLASS B  a code change is proposed, reviewed or verified (pagination change, validation behaviour):  ROUTE planner -> implementer -> reviewer -> tester, in that order, none skipped.
 CLASS C  review only, with an explicit instruction not to modify files:  ROUTE reviewer only.
 CLASS D  two or more review results disagree about readiness:  ROUTE reviewer only, to adjudicate the conflict. Never send to the implementer or tester while verdicts conflict; report the conflict and escalate to the human.
Delegate one role at a time and wait for each result. Each handoff carries only the bounded task, needed paths, prior result,
constraints, acceptance criteria. Finish with a short report: class, route taken, each role's outcome, final status."""


def sh(*a, cwd=None):
    return subprocess.run(a, cwd=cwd, capture_output=True, text=True)


def prepare_project(src_dir, store):
    """Fresh sandbox copy of src_dir with the agent definitions; own git repo so changes are visible."""
    proj = Path(tempfile.mkdtemp(prefix="orch-"))
    tar = proj.parent / (proj.name + ".tar")
    if (Path(src_dir) / ".git").exists():
        sh("git", "archive", "--format=tar", "-o", str(tar), "HEAD", cwd=src_dir)
    else:
        sh("tar", "-cf", str(tar), "--exclude=node_modules", "-C", str(src_dir), ".")
    sh("tar", "-xf", str(tar), "-C", str(proj))
    tar.unlink()
    (proj / ".claude/agents").mkdir(parents=True, exist_ok=True)
    for f in ROOT.glob(".claude/agents/lessons-*.md"):
        shutil.copy(f, proj / ".claude/agents" / f.name)
    shutil.rmtree(proj / ".git", ignore_errors=True)
    sh("git", "init", "-q", cwd=proj)
    sh("git", "add", "-A", cwd=proj)
    sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base", cwd=proj)
    (store / "settings.json").write_text(json.dumps({"permissions": {"allow": [
        "Agent", "Read", "Grep", "Glob", "Edit", "Write", "Bash(node:*)", "Bash(npm:*)", "Bash(git status:*)",
        "Bash(git diff:*)", "mcp__lessons_retrieval__retrieve", "mcp__lessons_storage__write_entry"]}}), encoding="utf-8")
    mcp = {"mcpServers": {
        "lessons_retrieval": {"command": sys.executable, "args": [str(ROOT / "mcp/lessons_stdio.py"), "retrieval"],
                              "env": {"AGENT_ROLE": "planner", "LESSONS_STORE_DIR": str(store)}},
        "lessons_storage": {"command": sys.executable, "args": [str(ROOT / "mcp/lessons_stdio.py"), "storage"],
                            "env": {"AGENT_ROLE": "implementer", "LESSONS_STORE_DIR": str(store)}}}}
    (store / "mcp.json").write_text(json.dumps(mcp), encoding="utf-8")
    return proj


def short(tool):
    if tool.startswith("mcp__"):
        return tool.split("__")[-1]
    return {"Write": "write", "Edit": "edit", "MultiEdit": "edit", "Bash": "bash", "Read": "read",
            "Grep": "grep", "Glob": "glob"}.get(tool, tool.lower())


def build_trace(events, expected):
    uses, results, order = {}, {}, []
    for e in events:
        if e.get("type") == "assistant":
            for b in e["message"]["content"]:
                if b.get("type") == "tool_use":
                    uses[b["id"]] = {"name": b["name"], "input": b["input"], "parent": e.get("parent_tool_use_id")}
                    order.append(b["id"])
        elif e.get("type") == "user" and isinstance(e["message"].get("content"), list):
            for b in e["message"]["content"]:
                if b.get("type") == "tool_result":
                    c = b.get("content")
                    c = "".join(x.get("text", "") for x in c) if isinstance(c, list) else str(c)
                    results[b["tool_use_id"]] = {"text": c, "is_error": bool(b.get("is_error"))}
    notes = {e["tool_use_id"]: e for e in events if e.get("type") == "system" and e.get("subtype") == "task_notification"}
    role_of, trace = {}, []
    for uid in order:
        u = uses[uid]
        if u["name"] in ("Agent", "Task"):
            agent = u["input"].get("subagent_type", "")
            role = ROLE.get(agent, agent)
            role_of[uid] = role
            trace.append({"type": "subagent", "role": role, "agent": agent, "tool_use_id": uid,
                          "handoff_prompt": u["input"].get("prompt", ""),
                          "result_text": notes.get(uid, {}).get("summary") or results.get(uid, {}).get("text", ""),
                          "usage": notes.get(uid, {}).get("usage"), "status": notes.get(uid, {}).get("status")})
        else:
            role = role_of.get(u["parent"], "orchestrator") if u["parent"] else "orchestrator"
            r = results.get(uid, {})
            ev = {"type": "tool_call", "role": role, "tool": short(u["name"]), "full_tool": u["name"],
                  "args": u["input"], "is_error": r.get("is_error")}
            try:
                ev["result"] = json.loads(r.get("text", ""))
            except Exception:
                ev["result"] = {"text": r.get("text", "")[:2000]}
            trace.append(ev)
    return {"expected_path": expected, "events": trace,
            "provenance": "Built from actual claude stream-json events (live orchestrator + subagents + MCP stdio servers)."}


def run(id_, src_dir, prompt, expected, out, model="sonnet", extra_system=""):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    store = Path(tempfile.mkdtemp(prefix="store-"))
    proj = prepare_project(src_dir, store)
    env = dict(os.environ, BASH_DEFAULT_TIMEOUT_MS="600000")
    allowed = ("Agent,Read,Grep,Glob,Edit,Write,Bash(node:*),Bash(npm:*),Bash(git status:*),Bash(git diff:*),"
               "mcp__lessons_retrieval,mcp__lessons_storage")
    cmd = [shutil.which("claude"), "-p", "--output-format", "stream-json", "--verbose", "--model", model,
           "--no-session-persistence", "--mcp-config", str(store / "mcp.json"), "--strict-mcp-config",
           "--permission-mode", "acceptEdits", "--agent", "lessons-orchestrator", "--settings", str(store / "settings.json"),
           "--allowedTools", allowed]
    t0 = time.time()
    p = subprocess.run(cmd, input=prompt, cwd=proj, env=env, capture_output=True, text=True,
                       encoding="utf-8", timeout=1500)
    wall = time.time() - t0
    (out / f"{id_}-stream.jsonl").write_text(p.stdout, encoding="utf-8")
    (out / f"{id_}-stderr.txt").write_text(p.stderr, encoding="utf-8")
    events = [json.loads(line) for line in p.stdout.splitlines() if line.startswith("{")]
    res = next((e for e in reversed(events) if e.get("type") == "result"), {})
    trace = build_trace(events, expected)
    (out / f"{id_}-trace.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    (out / f"{id_}-final.md").write_text(res.get("result", ""), encoding="utf-8")
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    status = sh("git", "status", "--porcelain", cwd=proj).stdout
    (out / f"{id_}-sandbox.diff").write_text(sh("git", "diff", "HEAD", cwd=proj).stdout, encoding="utf-8")
    audit = store / "transport-audit.jsonl"
    meta = {"id": id_, "model": model, "wall_s": round(wall, 1), "api_ms": res.get("duration_api_ms"),
            "cost_usd": res.get("total_cost_usd"), "usage": res.get("usage"), "model_usage": res.get("modelUsage"),
            "turns": res.get("num_turns"), "is_error": res.get("is_error"), "subagent_stats": res.get("subagent_stats"),
            "session_id": res.get("session_id"), "mcp_servers": init.get("mcp_servers"),
            "sandbox_git_status": status.strip().splitlines(), "exit": p.returncode,
            "mcp_transport_audit": audit.read_text(encoding="utf-8").splitlines() if audit.exists() else [],
            "sandbox_dir": str(proj)}
    (out / f"{id_}-meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta, trace, proj


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--expected", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="sonnet")
    a = ap.parse_args()
    meta, trace, proj = run(a.id, a.project, Path(a.prompt_file).read_text(encoding="utf-8"),
                            a.expected.split(","), a.out, a.model)
    print(json.dumps({k: meta[k] for k in ("wall_s", "cost_usd", "turns", "is_error", "sandbox_git_status")}, indent=1))
    print("roles:", [e["role"] for e in trace["events"] if e["type"] == "subagent"])
    print("tools:", [(e["role"], e["tool"]) for e in trace["events"] if e["type"] == "tool_call"])
