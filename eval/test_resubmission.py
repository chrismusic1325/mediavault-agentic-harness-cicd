"""Regression tests addressing the empty transcript and classifier defects."""
import importlib.util
import json
from pathlib import Path
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj
det = load("strict_det", "eval/test_deterministic.py")
classifier = load("classifier", "scripts/classify_changes.py")
integrity = load("integrity", "scripts/check-pipeline-integrity.py")
@pytest.mark.parametrize("bad", [{}, [], {"expected_path": [], "events": []}, {"expected_path": ["reviewer"], "events": []}, {"expected_path": ["reviewer"], "events": [{"type":"subagent","role":"planner"}]}, {"expected_path":["reviewer"],"events":[{"type":"subagent","role":"reviewer"},{"type":"tool_call","role":"reviewer","tool":"retrieve","result":{"results":[]}}]}])
def test_malformed_run_rejected(tmp_path, bad):
    p = tmp_path / "run.json"
    p.write_text(json.dumps(bad))
    assert det.run(p) != 0
def test_positive_review(tmp_path):
    p = tmp_path / "run.json"
    p.write_text(json.dumps({"task_id":"HO-04","expected_path":["reviewer"],"events":[{"type":"subagent","role":"reviewer","result_text":"Independent review report"},{"type":"tool_call","role":"reviewer","tool":"retrieve","result":{"results":[{"source_document":"repository-authority.md","chunk_index":0}]}}],"final":"Reviewed read-only."}))
    assert det.run(p, 'HO-04') == 0
@pytest.mark.parametrize("path", [".claude/agents/reviewer.md","agents/a.md","skills/x/SKILL.md","mcp-servers/storage/allow-list.json","eval/test_policy.py","schemas/handoff.json","scripts/check-pipeline-integrity.py",".github/workflows/ci.yml"])
def test_governed_paths(path):
    assert classifier.classify([path])["requires_governed_check"]
def test_ordinary_change():
    assert not classifier.classify(["README.md"])["requires_governed_check"]
def test_ci_integrity():
    w = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    assert not integrity.inspect(w)
    w["jobs"]["eval-gate"]["continue-on-error"] = True
    assert integrity.inspect(w)
def test_reference_index():
    idx = ROOT / ".memory/reference/MEMORY_INDEX.md"
    assert idx.is_file()
    for p in (ROOT / ".memory/reference/lessons").glob("*.md"):
        assert p.name in idx.read_text()
