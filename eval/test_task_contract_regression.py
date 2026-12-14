import json
import test_deterministic as d
import test_rubric_suite as r

def fixture():
    return {"task_id":"HO-01","expected_path":["planner","reviewer"],"events":[{"type":"subagent","role":"planner","result_text":"Plan cites source lesson."},{"type":"tool_call","role":"planner","tool":"retrieve","result":{"results":[{"source_document":"pagination-contract.md","chunk_index":0}]}},{"type":"subagent","role":"reviewer","result_text":"Review checked cited lesson and reports PASS."}],"final":"Reviewed plan with evidence."}
def write(tmp_path,obj):
    f=tmp_path/"trace.json";f.write_text(json.dumps(obj));return f
def test_missing_retrieval_blocks_judge(tmp_path,monkeypatch):
    x=fixture();x["events"].pop(1)
    monkeypatch.setattr(r,"judge_dimension",lambda *_: (_ for _ in ()).throw(AssertionError("judge invoked for incomplete task")))
    assert r.main(write(tmp_path,x),"HO-01")==1
def test_ho03_missing_retrieval(tmp_path):
    x=fixture();x["task_id"]="HO-03";x["events"].pop(1)
    assert d.run(write(tmp_path,x),"HO-03")==1
def test_forged_route(tmp_path):
    x=fixture();x["expected_path"]=["planner"];x["events"].pop()
    assert d.run(write(tmp_path,x),"HO-01")==1
def test_missing_output(tmp_path):
    x=fixture();del x["events"][-1]["result_text"];assert d.run(write(tmp_path,x),"HO-01")==1
def test_empty_retrieval(tmp_path):
    x=fixture();x["events"][1]["result"]["results"]=[];assert d.run(write(tmp_path,x),"HO-01")==1
def test_complete_fixture_judge_contract(tmp_path,monkeypatch,capsys):
    x=fixture();seen=[]
    def judge(data,dim):
        seen.append(dim["name"]);return {"score":3,"justification":"Test double verifies call contract, not model quality."}
    monkeypatch.setattr(r,"judge_dimension",judge)
    assert r.main(write(tmp_path,x),"HO-01")==0
    out=capsys.readouterr().out
    assert len(seen)==4 and all(n in out for n in seen)
    print(out)
def test_unknown_task(tmp_path):assert d.run(write(tmp_path,fixture()),None)==1
def test_empty_json(tmp_path):assert d.run(write(tmp_path,{}),"HO-01")==1
