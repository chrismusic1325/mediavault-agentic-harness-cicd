"""Minimal newline-delimited MCP JSON-RPC server over stdio.
Wraps the existing lessons retrieval/storage backends; the trusted launcher
sets role and server kind. No caller-supplied role or classification ceiling.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
def load_backend(kind):
    spec = importlib.util.spec_from_file_location("lessons_" + kind, ROOT / "mcp" / kind / "server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def schema(props, required):
    return {"type":"object","properties":props,"required":required,"additionalProperties":False}
STR = {"type":"string"}
TOOLS = {
    "retrieve": schema({"query":STR,"top_k":{"type":"integer","minimum":1,"maximum":10}},["query"]),
    "write_entry": schema({"project_id":STR,"entry_type":STR,"title":STR,"content":STR,"classification":STR},["project_id","entry_type","title","content","classification"]),
    "read_entry": schema({"project_id":STR,"entry_id":STR},["project_id","entry_id"]),
}
GRANTS = {
    "planner":{"retrieval":{"retrieve"}},
    "reviewer":{"retrieval":{"retrieve"}},
    "lessons-auditor":{"retrieval":{"retrieve"}},
    "implementer":{"storage":{"write_entry","read_entry"}},
    "orchestrator":{"retrieval":{"retrieve"},"storage":{"read_entry","write_entry"}},
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("retrieval","storage"))
    args = parser.parse_args()
    role = os.environ.get("AGENT_ROLE","")
    allowed = GRANTS.get(role,{}).get(args.kind,set())
    backend = load_backend(args.kind)
    state = Path(os.environ.get("LESSONS_STORE_DIR", ROOT / "logs" / "lessons"))
    state.mkdir(parents=True,exist_ok=True)
    if args.kind == "retrieval":
        backend.CORPUS = ROOT / ".memory/reference/lessons"
    else:
        backend.DB = state / "lessons.json"
        backend.AUDIT = state / "storage-audit.jsonl"

    def call(name, a):
        if name not in allowed:
            raise PermissionError("authorization_denied: " + role + ":" + name)
        if not isinstance(a,dict):
            raise ValueError("arguments must be an object")
        s=TOOLS[name]
        if not set(s["required"]).issubset(a) or set(a)-set(s["properties"]):
            raise ValueError("invalid arguments")
        for key,value in a.items():
            t=s["properties"][key]["type"]
            if t=="string" and (not isinstance(value,str) or not value.strip()):
                raise ValueError("invalid " + key)
            if t=="integer" and (type(value) is not int or not 1<=value<=10):
                raise ValueError("invalid " + key)
        if name=="retrieve":
            rows=backend.retrieve(a["query"], project="proj-lessons", classification_ceiling="internal",top_k=a.get("top_k",3))
            return {"results":[dict(row,source_document=".memory/reference/lessons/"+row["name"],chunk_index=0) for row in rows]}
        if a["project_id"]!="proj-lessons":
            raise PermissionError("wrong project scope")
        if name=="write_entry":
            return {"entry_id":backend.write_entry(**a,calling_role=role)}
        row=backend.read_entry(**a)
        if row.get("classification") not in {"public","internal"}:
            raise PermissionError("classification denied")
        return row

    for line in sys.stdin:
        req={}
        try:
            req=json.loads(line)
            method=req["method"]
            if "id" not in req:
                continue
            params=req.get("params",{})
            if method=="initialize":
                requested=params.get("protocolVersion")
                result={"protocolVersion":requested if requested in {"2024-11-05","2025-03-26","2025-06-18"} else "2025-03-26","capabilities":{"tools":{}},"serverInfo":{"name":"lessons_"+args.kind,"version":"1.1.0"}}
            elif method=="ping":
                result={}
            elif method=="tools/list":
                result={"tools":[{"name":n,"description":"Scoped MediaVault "+n,"inputSchema":TOOLS[n]} for n in sorted(allowed)]}
            elif method=="tools/call":
                try:
                    value=call(params["name"],params.get("arguments",{}))
                    outcome="allowed"
                except (PermissionError,ValueError,KeyError,TypeError) as exc:
                    value={"error":str(exc)}
                    outcome="denied_or_invalid"
                with (state/"transport-audit.jsonl").open("a",encoding="utf-8") as out:
                    out.write(json.dumps({"role":role,"server":"lessons_"+args.kind,"tool":params.get("name"),"outcome":outcome})+"\n")
                result={"content":[{"type":"text","text":json.dumps(value)}],"isError":outcome!="allowed"}
            else:
                print(json.dumps({"jsonrpc":"2.0","id":req["id"],"error":{"code":-32601,"message":"Method not found"}}),flush=True)
                continue
            response={"jsonrpc":"2.0","id":req["id"],"result":result}
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            response={"jsonrpc":"2.0","id":req.get("id") if isinstance(req,dict) else None,"error":{"code":-32602,"message":str(exc)}}
        print(json.dumps(response),flush=True)

if __name__=="__main__":
    main()
