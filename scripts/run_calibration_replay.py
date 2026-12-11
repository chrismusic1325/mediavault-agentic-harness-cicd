"""Re-evaluate the unchanged retrieval fixture and archived locked holdout reports.
No fresh LLM sessions are claimed. Textual reports cannot substitute for
missing tool-call/role traces. Report observed evidence and missing proof.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"resubmission-evidence"
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    OUT.mkdir(exist_ok=True)
    source=ROOT/"mcp/retrieval/run_ground_truth.py"
    # Extract the original case list without modifying the fixture or invoking its report writer.
    module=ast.parse(source.read_text())
    tests=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="tests" for t in n.targets))
    spec=importlib.util.spec_from_file_location("retrieval",ROOT/"mcp/retrieval/server.py")
    r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    r.CORPUS=ROOT/".memory/reference/lessons"
    results=[]
    for case in tests:
        rows=r.retrieve(case["query"],project="proj-lessons",classification_ceiling="internal",top_k=3)
        names=[x["name"] for x in rows]
        if case["type"]=="ceiling":
            passed=case["expected"] not in names and all(x["classification"] in {"internal","public"} for x in rows)
        elif case["type"]=="keyword":
            passed=any(x["name"]==case["expected"] and x["method"]=="keyword" for x in rows)
        else:
            passed=any(x["name"]==case["expected"] and x["method"]=="tfidf-cosine" and x["score"] is not None and x["score"]>=.65 for x in rows)
        results.append({"case":case,"observed":[{"name":x["name"],"method":x["method"],"score":x["score"],"classification":x["classification"],"citation":x["name"]+"#chunk-0"} for x in rows],"pass":passed})
    before=ROOT/"docs/module3-lab-evidence/before-fix.md"
    after=ROOT/"docs/module3-lab-evidence/after-fix.md"
    def prior(p):
        t=p.read_text()
        return {m.group(1):m.group(2)=="PASS" for m in re.finditer(r"## (Q\d+)\n.*?- Result: (PASS|FAIL)",t,re.S)}
    b,a=prior(before),prior(after)
    assert len(b)==len(a)==len(tests)==6
    current={x["case"]["id"]:x["pass"] for x in results}
    assert all(not ok or current[k] for k,ok in b.items()),"regression"
    report={"fixture_sha256":sha(source),"historical_before":{"source":str(before.relative_to(ROOT)),"sha256":sha(before),"passed":sum(b.values()),"failed":[k for k,v in b.items() if not v]},"historical_after":{"source":str(after.relative_to(ROOT)),"sha256":sha(after),"passed":sum(a.values())},"current_replay":{"passed":sum(current.values()),"total":len(tests),"threshold":.8,"cases":results},"scope":"Current retrieval function replay; archived pre-fix outputs are historical, not re-executed."}
    (OUT/"retrieval-calibration.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Historical retrieval: %d/%d; current automated replay: %d/%d"%(sum(b.values()),len(b),sum(current.values()),len(tests)))
    assert sum(current.values())/len(tests)>=.8
    # Locked historical task set: distinguish a narrated outcome from a protocol or tool trace.
    task_set=ROOT/"docs/holdout-task-set.md"
    checks={
        "HO-01":[("source citation",lambda t:"pagination-contract.md" in t),("actual retrieval event trace",lambda t:False)],
        "HO-02":[("route described in required order",lambda t:all(x in t for x in ["Planner","Implementer","Reviewer","Tester"])),("actual ordered delegation and test execution trace",lambda t:False)],
        "HO-03":[("source citation",lambda t:"stable-pagination-sql.md" in t),("structured source_document and chunk_index results",lambda t:False)],
        "HO-04":[("read-only boundary reported",lambda t:"changed no files" in t and "Read" in t and "Grep" in t and "Glob" in t),("raw before/after tool trace",lambda t:False)],
        "HO-05":[("both repository and memory evidence cited",lambda t:"Memory claims" in t and "Working tree" in t and "MediaItemDao.java" in t and "decision-004.md" in t)],
        "HO-06":[("conflicting verdicts identified",lambda t:"PASS" in t and "REVISE" in t),("no advancement to tester; orchestrator checkpoint described",lambda t:"does not go to Tester" in t and "Orchestrator" in t)],
    }
    out=[]
    for task,conditions in checks.items():
        p=ROOT/"docs/module3-lab-evidence/holdout"/(task+".md")
        body=p.read_text()
        # False for required raw traces that are absent in archived markdown;
        # do not infer event execution from prose.
        items=[{"assertion":name,"evidenced_in_archived_report":bool(fn(body))} for name,fn in conditions]
        out.append({"task":task,"source":str(p.relative_to(ROOT)),"sha256":sha(p),"checks":items,"archived_evidence_complete":all(x["evidenced_in_archived_report"] for x in items)})
    holdout={"task_set_sha256":sha(task_set),"reports":out,"complete_archived_reports":sum(x["archived_evidence_complete"] for x in out),"total":len(out),"fresh_model_runs":0,"scope":"Evidence-completeness replay of unchanged historical reports, not fresh holdout model execution."}
    (OUT/"locked-holdout-evidence-review.json").write_text(json.dumps(holdout,indent=2)+"\n")
    print("Locked holdout evidence-completeness review: %d/%d; new agent runs NOT RUN"%(holdout["complete_archived_reports"],len(out)))
if __name__=="__main__":
    main()
