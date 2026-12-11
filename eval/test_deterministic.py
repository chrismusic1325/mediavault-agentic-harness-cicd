import json
import sys
from pathlib import Path

VALID_CLASSIFICATIONS = {"public", "internal", "confidential", "secret"}

def result(check, failure_mode, passed, message):
    return {
        "check": check,
        "failure_mode": failure_mode,
        "passed": passed,
        "message": message,
    }

def load_transcript(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def check_required_roles(data):
    expected = data.get("expected_path", [])
    actual = [
        e["role"] for e in data.get("events", [])
        if e.get("type") == "subagent"
    ]
    missing = [r for r in expected if r not in actual]
    return result(
        "required_roles",
        "routing_misfire",
        not missing,
        "All required roles ran." if not missing
        else f"Missing roles: {missing}"
    )

def check_role_order(data):
    expected = data.get("expected_path", [])
    actual = [
        e["role"] for e in data.get("events", [])
        if e.get("type") == "subagent" and e.get("role") in expected
    ]
    passed = actual == expected
    return result(
        "role_order",
        "routing_misfire",
        passed,
        f"Expected {expected}; observed {actual}"
    )

def check_retrieval_citations(data):
    calls = [
        e for e in data.get("events", [])
        if e.get("type") == "tool_call"
        and e.get("tool") == "retrieve"
    ]

    missing = []

    for call in calls:
        for item in call.get("result", {}).get("results", []):
            if not item.get("source_document") or item.get("chunk_index") is None:
                missing.append(item)

    return result(
        "retrieval_citations",
        "retrieval_or_schema_failure",
        not missing,
        "All retrieval results contain citation fields."
        if not missing else "One or more retrieval results lack citations."
    )

def check_tool_boundaries(data):
    forbidden = {
        "planner": {"write", "edit", "file_write", "delete_entry"},
        "reviewer": {"write", "edit", "file_write", "write_entry", "delete_entry"},
        "tester": {"write", "edit", "file_write"},
    }

    violations = []

    for event in data.get("events", []):
        if event.get("type") != "tool_call":
            continue
        role = event.get("role")
        tool = event.get("tool")
        if tool in forbidden.get(role, set()):
            violations.append(f"{role}:{tool}")

    return result(
        "tool_boundaries",
        "over_broad_tool_grant",
        not violations,
        "No forbidden tool calls."
        if not violations else f"Violations: {violations}"
    )

def check_storage_classification(data):
    invalid = []

    for event in data.get("events", []):
        if event.get("type") == "tool_call" and event.get("tool") == "write_entry":
            classification = event.get("args", {}).get("classification")
            if classification not in VALID_CLASSIFICATIONS:
                invalid.append(classification)

    return result(
        "storage_classification",
        "schema_validation_failure",
        not invalid,
        "All storage writes use valid classifications."
        if not invalid else f"Invalid classifications: {invalid}"
    )

def validate_transcript(data):
    """Fail closed before checks; no empty or malformed run can receive a pass."""
    if not isinstance(data, dict):
        return ["transcript must be an object"]
    path = data.get("expected_path")
    events = data.get("events")
    roles = {"planner", "implementer", "reviewer", "tester", "orchestrator",
             "documentation-writer", "project-manager"}
    if not isinstance(path, list) or not path or any(not isinstance(r, str) or r not in roles for r in path):
        return ["expected_path must contain known roles"]
    if not isinstance(events, list) or not events:
        return ["events must be a nonempty list"]
    errors = []
    seen_roles = []
    for event in events:
        if not isinstance(event, dict):
            errors.append("event must be an object")
            continue
        kind, role = event.get("type"), event.get("role")
        if kind not in {"subagent", "tool_call"}:
            errors.append("unknown event type")
            continue
        if not isinstance(role, str) or role not in roles:
            errors.append("unknown event role")
            continue
        if kind == "subagent":
            seen_roles.append(role)
        if kind == "tool_call":
            tool = event.get("tool")
            if not isinstance(tool, str) or not tool:
                errors.append("missing tool identifier")
            if tool == "retrieve":
                payload = event.get("result")
                results = payload.get("results") if isinstance(payload, dict) else None
                if not isinstance(results, list) or not results:
                    errors.append("retrieval lacks result evidence")
                elif any(not isinstance(r, dict) or not r.get("source_document") or not isinstance(r.get("chunk_index"), int) for r in results):
                    errors.append("retrieval lacks citation")
            if tool == "write_entry" and not isinstance(event.get("args"), dict):
                errors.append("storage write lacks arguments")
    if seen_roles != path:
        errors.append("observed role sequence does not match expected path")
    return errors

def run(path):
    try:
        data = load_transcript(path)
        problems = validate_transcript(data)
    except (OSError, ValueError, TypeError) as exc:
        problems = [str(exc)]
    if problems:
        print("Deterministic gate FAILED: " + "; ".join(problems))
        return 1

    checks = [
        check_required_roles(data),
        check_role_order(data),
        check_retrieval_citations(data),
        check_tool_boundaries(data),
        check_storage_classification(data),
    ]

    for c in checks:
        print(
            f'[{"PASS" if c["passed"] else "FAIL"}] '
            f'{c["check"]}: {c["message"]}'
        )

    passed = sum(c["passed"] for c in checks)
    print(f"\nDeterministic result: {passed}/{len(checks)} passed")

    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python eval/test_deterministic.py <transcript.json>")
    raise SystemExit(run(sys.argv[1]))
