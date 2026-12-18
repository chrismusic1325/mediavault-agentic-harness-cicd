# Exercise 4.1: observed policy verification

Parent: 02203be280cfd51a7e6ab1a82a703de100ba1e4b (coursework-resubmission-dec14). The exercised overlay is the already-prepared Exercise 4.1 policy, launcher and allow-lists. Relative artifact hashes are included.

- Ran `python -m pytest eval/test_policy.py -v -p no:cacheprovider` with the real repository suite. Six of six passed. The archived console evidence omits local workspace paths.
- Ran `bash -n scripts/run-agent.sh`; exit 0.
- Ran `python scripts/run_lessons_mcp_evidence.py --output <disposable>` using the committed stdio adapter and temporary fixture store. The driver passed initialize/list/call, permitted retrieval/citations, persisted allowed write/restart/read, six expected denials, auditor classification filtering and store integrity.
- No agent model, credential, Docker runner, or network used for these local checks. The existing December Inspector and hosted role-specific launcher evidence are independent historical runs, not re-executed here. A new authenticated single-boundary model run is not supplied by this commit.
