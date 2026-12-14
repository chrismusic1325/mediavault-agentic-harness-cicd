import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from test_deterministic import run as run_deterministic

ROOT = Path(__file__).resolve().parent
RUBRIC = ROOT / "rubric.json"

def judge_dimension(transcript, dimension):
    prompt = f"""
You are grading one completed MediaVault agentic workflow run.

Return ONLY JSON:
{{"score": 1, "justification": "..." }}

Use an integer score from 1 through 4.

Dimension:
{json.dumps(dimension, indent=2)}

Transcript:
{json.dumps(transcript, indent=2)}

Judge only the named dimension and use evidence present in the transcript.
"""

    proc = subprocess.run(
        [
            shutil.which("claude") or "claude",
            "-p",
            "--output-format",
            "json"
        ],
        input=prompt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180
    )

    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "Claude judge failed")

    envelope = json.loads(proc.stdout)
    log_dir = os.environ.get("RUBRIC_LOG_DIR")
    if log_dir:
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        (Path(log_dir) / f"judge-{dimension['name'].replace(' ', '_')}.json").write_text(
            json.dumps({k: envelope.get(k) for k in ("result", "usage", "total_cost_usd", "duration_ms", "duration_api_ms", "modelUsage", "session_id")}, indent=2), encoding="utf-8")
    raw = envelope.get("result", proc.stdout)

    if isinstance(raw, dict):
        return raw

    return json.loads(raw)

def main(path, task_id=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("Running deterministic gate...")
    if run_deterministic(path, task_id) != 0:
        print("\nRubric suite BLOCKED: deterministic gate failed.")
        return 1

    transcript = json.loads(Path(path).read_text(encoding="utf-8"))
    rubric = json.loads(RUBRIC.read_text(encoding="utf-8"))

    scores = []

    print("\nRunning rubric-scored layer...")

    for dimension in rubric["dimensions"]:
        judged = judge_dimension(transcript, dimension)
        score = judged["score"]
        if type(score) is not int or not 1 <= score <= 4 or not isinstance(judged.get("justification"), str) or not judged["justification"].strip():
            raise ValueError("invalid rubric score or missing evidence justification")
        scores.append(score)

        print(
            f'{dimension["name"]}: {score}/4 — '
            f'{judged["justification"]}'
        )

    average = sum(scores) / len(scores)
    threshold = rubric["overall_pass_threshold"]
    passed = average >= threshold and all(s >= d["pass_threshold"] for s, d in zip(scores, rubric["dimensions"]))

    print(f"\nAggregate rubric score: {average:.2f}/4")
    print("Rubric result:", "PASS" if passed else "FAIL")

    return 0 if passed else 1

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python eval/test_rubric_suite.py <transcript.json> <task_id>")
    raise SystemExit(main(sys.argv[1], sys.argv[2]))
