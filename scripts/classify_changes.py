"""Fail-closed, dependency-free change classifier for actual governed paths."""
import argparse
import json
from pathlib import Path

PREFIXES = (".agents/", ".skills/", ".claude/", "agents/", "skills/", "mcp/", "mcp-servers/", "eval/", "schemas/", "scripts/", ".github/workflows/", ".memory/")
POLICY = ("docs/governance-policy.md", "docs/routing-and-tool-grant-map.md", "Dockerfile", "docker-entrypoint.sh", "requirements.txt", "CLAUDE.md")
def classify(paths):
    paths = sorted(set(p.strip() for p in paths if p.strip()))
    governed = any(p.startswith(PREFIXES) or p in POLICY for p in paths)
    policy = any(p in POLICY or p.startswith((".agents/", ".skills/", ".claude/", "agents/", "skills/", "mcp/", "mcp-servers/", "scripts/", ".github/workflows/", ".memory/")) for p in paths)
    return {"changed_files": paths, "requires_governed_check": governed, "touches_policy": policy}
if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--github-output")
    args = ap.parse_args()
    result = classify(Path(args.input).read_text().splitlines())
    print(json.dumps(result))
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as f:
            f.write("changed-files=" + " ".join(result["changed_files"]) + "\n")
            for name in ("requires_governed_check", "touches_policy"):
                f.write(name.replace("_", "-") + "=" + str(result[name]).lower() + "\n")
