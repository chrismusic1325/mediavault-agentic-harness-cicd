"""Fixed cases and measured deterministic validation; no model calls."""
import json
from pathlib import Path
from statistics import median
import time
from validate_handoff_deterministic import validate
ROOT=Path(__file__).resolve().parents[1]
schema=json.loads((ROOT/"schemas/handoff.json").read_text())
good={"task_id":"T-1","summary":"Review pagination","owner":"reviewer"}
cases=[("valid",good,True),("long",dict(good,summary="x"*500),True),("extra",dict(good,priority="high"),True),("blank",dict(good,summary=""),False),("whitespace",dict(good,summary="  "),False),("null",dict(good,summary=None),False),("missing",{"task_id":"T-1","summary":"Review"},False),("wrong_type",dict(good,owner=1),False)]
def main():
    records=[]
    for name,doc,expected in cases:
        durations=[]
        outputs=[]
        for _ in range(1000):
            start=time.perf_counter_ns()
            result=validate(doc,schema)
            durations.append((time.perf_counter_ns()-start)/1e6)
            outputs.append(json.dumps(result))
        records.append({"case":name,"expected_valid":expected,"observed_valid":not json.loads(outputs[0]),"pass":(not json.loads(outputs[0]))==expected,"median_ms":median(durations),"max_ms":max(durations),"repeatable":len(set(outputs))==1})
    report={"predeclared_thresholds":{"accuracy":1.0,"repeatability":1.0,"median_ms_per_case_max":10,"model_calls":0},"repetitions_per_case":1000,"cases":records,"model_calls":0,"model_token_cost_usd":0,"historical_agent_baseline":{"reported_seconds":45,"reported_usd":0.003,"source":"docs/adr/ADR-001-json-schema-validation-deterministic-conversion.md","note":"Historical reported data; not a new paired agent measurement."}}
    report["pass"]=all(r["pass"] and r["repeatable"] and r["median_ms"]<=10 for r in records)
    out=ROOT/"resubmission-evidence";out.mkdir(exist_ok=True)
    (out/"conversion-benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    return 0 if report["pass"] else 1
if __name__=="__main__":
    raise SystemExit(main())
