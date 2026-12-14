"""Verify two-layer control flow with an explicit fixture judge (not LLM scores)."""
import importlib.util
import json
from pathlib import Path
import sys
import pytest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
spec=importlib.util.spec_from_file_location("rubric_integration_suite",HERE/"test_rubric_suite.py")
suite=importlib.util.module_from_spec(spec);spec.loader.exec_module(suite)
def transcript(tmp_path, valid=True):
    p=tmp_path/"trace.json"
    p.write_text(json.dumps({"task_id":"HO-04","expected_path":["reviewer"],"events":[{"type":"subagent","role":"reviewer","result_text":"Independent review report."}],"final":"Review complete."} if valid else {}))
    return p
def test_malformed_blocks_rubric(tmp_path,monkeypatch):
    def forbidden(*args): raise AssertionError("judge invoked on invalid trace")
    monkeypatch.setattr(suite,"judge_dimension",forbidden)
    assert suite.main(transcript(tmp_path,False),'HO-04')==1
def test_valid_invokes_every_dimension(tmp_path,monkeypatch):
    calls=[]
    def judge(t,d):
        calls.append(d["name"])
        return {"score":3,"justification":"Fixture test score; not model output."}
    monkeypatch.setattr(suite,"judge_dimension",judge)
    assert suite.main(transcript(tmp_path),'HO-04')==0
    assert len(calls)==4
def test_average_cannot_hide_failed_dimension(tmp_path,monkeypatch):
    scores=iter([4,4,4,2])
    monkeypatch.setattr(suite,"judge_dimension",lambda t,d:{"score":next(scores),"justification":"Fixture score."})
    assert suite.main(transcript(tmp_path),'HO-04')==1
@pytest.mark.parametrize("bad",[0,5,True,"4",3.5])
def test_invalid_judge_output_rejected(tmp_path,monkeypatch,bad):
    monkeypatch.setattr(suite,"judge_dimension",lambda t,d:{"score":bad,"justification":"Fixture."})
    with pytest.raises(ValueError):
        suite.main(transcript(tmp_path),'HO-04')
