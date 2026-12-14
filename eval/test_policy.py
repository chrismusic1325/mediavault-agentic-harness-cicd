from pathlib import Path
import re


ROOT = Path(".")


def test_governance_policy_exists():
    assert (ROOT / "docs" / "governance-policy.md").exists(), (
        "Missing docs/governance-policy.md"
    )


def test_ci_step_design_exists():
    assert (ROOT / "docs" / "ci-step-design.md").exists(), (
        "Missing docs/ci-step-design.md"
    )


def test_workflow_exists_at_repo_root():
    assert (ROOT / ".github" / "workflows" / "ci.yml").exists(), (
        "Workflow must live at .github/workflows/ci.yml"
    )


def test_workflow_does_not_hardcode_anthropic_key():
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    forbidden_patterns = [
        r"sk-ant-[A-Za-z0-9_\-]+",
        r"ANTHROPIC_API_KEY\s*=\s*sk-",
    ]

    for pattern in forbidden_patterns:
        assert not re.search(pattern, workflow), (
            "Do not hardcode Anthropic keys in the workflow. "
            "Use ${{ secrets.ANTHROPIC_API_KEY }}."
        )


def test_policy_gate_is_not_continue_on_error():
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    policy_section_start = workflow.find("policy-gate:")
    assert policy_section_start != -1, "Missing policy-gate job"

    next_job_start = workflow.find("\n  governed-file-gate:", policy_section_start)
    section = workflow[policy_section_start:next_job_start]

    assert "continue-on-error: true" not in section, (
        "policy-gate must remain a real gate, not advisory."
    )


def test_lessons_auditor_policy_and_launcher():
    import json
    storage=json.loads((ROOT/"mcp-servers/storage/allow-list.json").read_text())
    retrieval=json.loads((ROOT/"mcp-servers/retrieval/allow-list.json").read_text())
    assert all("lessons-auditor" not in roles for roles in storage.values())
    assert retrieval["retrieve"]["lessons-auditor"]=={"granted":True,"classification_ceiling":"internal"}
    launcher=(ROOT/"scripts/run-agent.sh").read_text().split('if [ "$ROLE" = lessons-auditor ]; then',1)[1].split("fi",1)[0]
    assert "/workspace:ro" in launcher and "--network none" in launcher and "/memory" not in launcher
