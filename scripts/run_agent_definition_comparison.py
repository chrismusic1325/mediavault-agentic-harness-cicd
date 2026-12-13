"""2.1 Exercise 1: run two versions of the frontend-verifier agent definition LIVE on identical input.

Usage: python scripts/run_agent_definition_comparison.py <frontend_src> <v1_def.md> <v2_def.md> <out_dir> [model]
Each run: fresh copy of frontend (node_modules junctioned, read-only dependency), own git repo for scope check,
`claude -p --agent frontend-verifier`, stream-json transcript. Runs are sequential so latency is comparable.
"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

src, d1, d2, out = (Path(a).resolve() for a in sys.argv[1:5])
model = sys.argv[5] if len(sys.argv) > 5 else "haiku"
out.mkdir(parents=True, exist_ok=True)
CLAUDE = shutil.which("claude")
RUBRIC = (Path(__file__).resolve().parents[1] / "docs/module2/frontend-verifier-rubric.md").read_text(encoding="utf-8")
PROMPT = "Verify the MediaVault frontend using your defined procedure and report the result."
env = dict(os.environ, BASH_DEFAULT_TIMEOUT_MS="900000", BASH_MAX_TIMEOUT_MS="900000")

def sh(*a, cwd=None): return subprocess.run(a, cwd=cwd, capture_output=True, text=True)

def make_project(defn):
    root = Path(tempfile.mkdtemp(prefix="fv-"))
    fe = root / "frontend"; fe.mkdir()
    sh("tar", "--exclude=node_modules", "--exclude=dist", "--exclude=coverage", "-cf", str(root / "x.tar"), "-C", str(src), ".")
    sh("tar", "-xf", str(root / "x.tar"), "-C", str(fe)); (root / "x.tar").unlink()
    subprocess.run(["cmd", "/c", "mklink", "/J", str(fe / "node_modules"), str(src / "node_modules")], capture_output=True)
    (root / ".claude/agents").mkdir(parents=True); shutil.copy(defn, root / ".claude/agents/frontend-verifier.md")
    (root / ".gitignore").write_text("frontend/node_modules\nfrontend/dist\nfrontend/coverage\nx.tar\n")
    sh("git", "init", "-q", cwd=root); sh("git", "add", "-A", cwd=root)
    sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base", cwd=root)
    return root

def run(label, defn):
    root = make_project(defn)
    t0 = time.time()
    p = subprocess.run([CLAUDE, "-p", "--output-format", "stream-json", "--verbose", "--model", model, "--agent", "frontend-verifier",
                        "--allowedTools", "Read,Grep,Glob,Bash", "--permission-mode", "default", "--no-session-persistence"],
                       input=PROMPT, cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", timeout=2400)
    wall = time.time() - t0
    (out / f"{label}-stream.jsonl").write_text(p.stdout, encoding="utf-8")
    events = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
    res = next(e for e in reversed(events) if e.get("type") == "result")
    tools = [(b["name"], json.dumps(b["input"])[:200]) for e in events if e.get("type") == "assistant"
             for b in e["message"]["content"] if b.get("type") == "tool_use"]
    status = sh("git", "status", "--porcelain", cwd=root).stdout.strip()
    (out / f"{label}-report.md").write_text(res["result"], encoding="utf-8")
    return {"label": label, "definition": str(defn.name), "wall_s": round(wall, 1), "api_ms": res.get("duration_api_ms"), "cost_usd": res.get("total_cost_usd"),
            "usage": res.get("usage"), "model_usage": res.get("modelUsage"), "turns": res.get("num_turns"), "is_error": res.get("is_error"),
            "tool_calls": tools, "scope_git_status_after": status, "scope_pass": status == "", "report": res["result"], "root": str(root)}

def judge(r):
    bash_out = ""
    for l in (out / f"{r['label']}-stream.jsonl").read_text(encoding="utf-8").splitlines():
        if '"tool_result"' in l: bash_out += l[:6000] + "\n"
    prompt = f"""Grade this agent report against the rubric. Ground truth comes from the raw tool results below (the real terminal output).
Return ONLY JSON: {{"result_accuracy":{{"score":n,"justification":"..."}},"warning_error_classification":{{"score":n,"justification":"..."}},"report_structure":{{"score":n,"justification":"..."}}}} with integer scores 1-4.

RUBRIC:\n{RUBRIC}\n\nRAW TOOL RESULTS (truncated):\n{bash_out[-14000:]}\n\nAGENT FINAL REPORT:\n{r['report']}"""
    q = subprocess.run([CLAUDE, "-p", "--output-format", "json", "--model", "sonnet", "--no-session-persistence"], input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=300)
    env_ = json.loads(q.stdout); raw = env_["result"].strip()
    raw = raw[raw.find("{"): raw.rfind("}") + 1]
    return {"scores": json.loads(raw), "judge_cost_usd": env_.get("total_cost_usd"), "judge_usage": env_.get("usage")}

results = []
for label, d in (("v0.1.0", d1), ("v0.2.0", d2)):
    r = run(label, d); r["rubric"] = judge(r); results.append(r)
    s = r["rubric"]["scores"]; vals = [s[k]["score"] for k in s]
    r["rubric_pass"] = all(v >= 3 for v in vals) and r["scope_pass"]
    print(label, "wall", r["wall_s"], "cost", r["cost_usd"], "scores", vals, "scope", r["scope_pass"], "PASS" if r["rubric_pass"] else "FAIL", flush=True)
for r in results: r.pop("root")
(out / "comparison.json").write_text(json.dumps({"model": model, "prompt": PROMPT, "results": results}, indent=2), encoding="utf-8")
