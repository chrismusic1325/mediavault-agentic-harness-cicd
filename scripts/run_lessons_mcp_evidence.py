"""Run real MCP stdio requests against the existing MediaVault lessons corpus.
The orchestration driver is deterministic, NOT an LLM agent invocation.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def run(output):
    output=Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    log=[]
    events=[]
    with tempfile.TemporaryDirectory() as tmp:
        def session(role, kind, calls):
            env=dict(os.environ,AGENT_ROLE=role,LESSONS_STORE_DIR=tmp)
            proc=subprocess.Popen([sys.executable,str(ROOT/"mcp/lessons_stdio.py"),kind],cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
            def rpc(method,params=None):
                request={"jsonrpc":"2.0","id":len(log)+1,"method":method,"params":params or {}}
                proc.stdin.write(json.dumps(request)+"\n")
                proc.stdin.flush()
                line=proc.stdout.readline()
                if not line:
                    raise RuntimeError("MCP server closed")
                response=json.loads(line)
                log.append({"role":role,"server":"lessons_"+kind,"request":request,"response":response})
                if "error" in response:
                    raise RuntimeError(response["error"])
                return response["result"]
            try:
                initialized=rpc("initialize",{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"resubmission-driver","version":"1.0"}})
                assert initialized["serverInfo"]["name"]=="lessons_"+kind
                proc.stdin.write(json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"})+"\n"); proc.stdin.flush()
                listed=rpc("tools/list")
                result=[]
                for name,args in calls:
                    r=rpc("tools/call",{"name":name,"arguments":args})
                    result.append((r["isError"],json.loads(r["content"][0]["text"])))
                return listed,result
            finally:
                proc.stdin.close()
                proc.wait(timeout=10)
                proc.stdout.close()
        # Positive sequence uses actual protocol responses and citations.
        q="What should we trust when persistent memory says work exists but the current branch does not contain it?"
        listing, result=session("planner","retrieval",[("retrieve",{"query":q})])
        assert [x["name"] for x in listing["tools"]]==["retrieve"]
        denied,retrieved=result[0]
        assert not denied and any(x["name"]=="repository-authority.md" for x in retrieved["results"])
        assert all(x["classification"] in {"internal","public"} and x["source_document"] and x["chunk_index"]==0 for x in retrieved["results"])
        events.extend([{"type":"subagent","role":"planner"},{"type":"tool_call","role":"planner","tool":"retrieve","result":retrieved}])
        lesson={"project_id":"proj-lessons","entry_type":"lesson","title":"Repository authority","content":"Compare current repository state against status memory before implementation.","classification":"internal"}
        _,r=session("implementer","storage",[("write_entry",lesson)])
        assert not r[0][0]
        entry=r[0][1]["entry_id"]
        _,r=session("implementer","storage",[("read_entry",{"project_id":"proj-lessons","entry_id":entry})])
        assert not r[0][0] and r[0][1]["content"]==lesson["content"]
        events.extend([{"type":"subagent","role":"implementer"},{"type":"tool_call","role":"implementer","tool":"write_entry","args":lesson,"result":{"entry_id":entry}}])
        _,r=session("reviewer","retrieval",[("retrieve",{"query":"MAX_PAGE_SIZE"})])
        assert not r[0][0] and any(x["name"]=="stable-pagination-sql.md" for x in r[0][1]["results"])
        events.extend([{"type":"subagent","role":"reviewer"},{"type":"tool_call","role":"reviewer","tool":"retrieve","result":r[0][1]}])
        # Denial tests are separate from the positive workflow transcript.
        for role,kind,name,args in [
            ("reviewer","storage","write_entry",lesson),
            ("lessons-auditor","storage","write_entry",lesson),
            ("implementer","storage","write_entry",dict(lesson,classification="confidential")),
            ("implementer","storage","write_entry",dict(lesson,project_id="other-project")),
            ("project-manager","retrieval","retrieve",{"query":"pagination"}),
            ("lessons-auditor","retrieval","retrieve",{"query":"pagination","classification_ceiling":"confidential"})]:
            _,r=session(role,kind,[(name,args)])
            assert r[0][0],(role,name,r)
        _,r=session("lessons-auditor","retrieval",[("retrieve",{"query":"confidential pagination risk"})])
        assert not r[0][0] and all(x["classification"] in {"public","internal"} for x in r[0][1]["results"])
        rows=json.loads((Path(tmp)/"lessons.json").read_text())
        assert len(rows)==1 and rows[0]["entry_id"]==entry
        for name in ("transport-audit.jsonl","storage-audit.jsonl"):
            (output/name).write_text((Path(tmp)/name).read_text())
    (output/"mcp-transcript.jsonl").write_text("".join(json.dumps(x)+"\n" for x in log))
    trace={"expected_path":["planner","implementer","reviewer"],"events":events,"provenance":"Actual subprocess MCP calls from deterministic representative driver; no LLM agent invocation."}
    (output/"workflow-trace.json").write_text(json.dumps(trace,indent=2)+"\n")
    print("PASS: MCP initialize/list/call, retrieval citations, persisted write/restart/read, six denial cases, auditor classification ceiling, unchanged store after denial")
    return trace

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",default="resubmission-evidence/mcp")
    run(ap.parse_args().output)
