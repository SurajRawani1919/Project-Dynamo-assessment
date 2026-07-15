# Project Dynamo Assessment — Fix the Broken Terminal-Bench Task

This repo documents the diagnosis and fix of a broken Terminal-Bench 2 (Harbor)
task (`log-report/`) that parses an Apache-style access log into a small JSON
summary report. The task authoring was broken in several ways; this README
walks through what was wrong, what was changed, and how the fix was verified.

## Step 1 — Diagnose

Extracted `fix-task-broken.tar.gz` and inspected every file in `log-report/`:
`task.toml`, `instruction.md`, `environment/Dockerfile`,
`environment/access.log`, `environment/solution_hint.py`, `solution/solve.sh`,
`solution/solve.py`, `tests/test.sh`, `tests/test_outputs.py`.

Installed Harbor (`uv tool install harbor`) and Docker (via WSL Ubuntu, since
this workspace is Windows), then ran:

```bash
harbor run -p log-report -a oracle    # crashed before even building
harbor run -p log-report --agent nop
```

Both crashed immediately with:

```
ValueError: Either datasets or tasks must be provided.
```

Reading Harbor's own source (`harbor/models/task/task.py`,
`harbor/models/task/config.py`) traced this to `Task.is_valid_dir()` silently
returning `False` whenever `task.toml` fails Pydantic validation — which is
exactly what was happening here.

### Defects found

| # | File | Defect |
|---|------|--------|
| 1 | `task.toml` | `artifacts = "/app/out.json"` is a bare **string**, but Harbor's schema requires `artifacts` to be a **list** (`list[str \| ArtifactConfig]`). This single bug fails schema validation and makes Harbor unable to recognize the directory as a task at all. It also pointed at the wrong path — the task actually writes `/app/report.json`. |
| 2 | `environment/Dockerfile` | `FROM python:latest` — not reproducible, not pinned by digest. |
| 3 | `environment/Dockerfile` + `environment/solution_hint.py` | The Dockerfile `COPY`'d `solution_hint.py` — a full working reference solution — straight into the agent's own container, letting any agent trivially "solve" the task by reading or running it. |
| 4 | `tests/test.sh` | Wrote the reward to `/app/reward.txt`, an **agent-writable path inside the same container**, instead of Harbor's real grading location `/logs/verifier/reward.txt`. Also never produced `/logs/verifier/ctrf.json` despite `pytest-json-ctrf` being installed. |
| 5 | `tests/test_outputs.py` | Only asserted `report.json` **exists** and is **non-empty** — never checked any field. Any garbage file (`{}`, plain text, wrong values) would score reward 1. |
| 6 | `instruction.md` | Vague prose with no output path, no field schema, and no numbered success criteria — inconsistent with what the verifier checked. |

Confirmed **not** defects (ruled out by direct inspection/testing):
- `environment/access.log` — valid, well-formed, 6 log lines.
- No network access is required to solve the task.
- `solution/solve.sh` / `solution/solve.py` compute the correct answer.
- `memory_mb = 2048` is more than sufficient; the verifier runs in ~15–25s.

## Step 2 — Fixes

**`task.toml`**
- `artifacts = "/app/out.json"` → `artifacts = ["/app/report.json"]` (correct
  type, correct path).
- Kept `[metadata]` fields exactly as the template requires (`category`,
  `subcategory`, `task_objective`, `artifact_type`, `expert_time_estimate_hours`,
  `model_tested`, `agent_tested`, `difficulty_explanation`,
  `solution_explanation`, `verification_explanation`) and `[environment]`'s
  `allow_internet` / `mcp_servers` fields.

**`environment/Dockerfile`**
- Pinned the base image by digest:
  `FROM python@sha256:baf89808ec37adeaab83cec287adb4a2afa4a11c1d51e961c7ec737877e61af6`
  (= `python:3.11-slim`).
- Removed `COPY solution_hint.py /app/solution_hint.py`.

**`environment/solution_hint.py`**
- Deleted. It was a leaked duplicate of the oracle solution.

**`tests/test.sh`**
- Now runs `pytest /tests/test_outputs.py -rA --ctrf /logs/verifier/ctrf.json`
  and writes the reward to `/logs/verifier/reward.txt` (Harbor's real
  convention, confirmed by reading Harbor's source and its official
  `pytest-tests` task template).

**`tests/test_outputs.py`**
- Rewritten to parse `report.json` and assert `total_requests`, `unique_ips`,
  and `top_path` against ground truth computed independently of the agent's
  output (hardcoded from the fixed `access.log` fixture, so it can't be gamed
  by editing the log). Each test's docstring names the `instruction.md`
  success criterion it verifies (one test per criterion, 1:1).

**`instruction.md`**
- Rewritten with the exact output path/schema and 4 numbered success
  criteria that map 1:1 to the 4 checks in `test_outputs.py`.

## Step 3 — Evidence

### Passing verifier output

`harbor run -p log-report -a oracle` → **reward 1.0**

```
/logs/verifier/reward.txt: 1
ctrf.json summary: "tests": 4, "passed": 4, "failed": 0
```

`harbor run -p log-report --agent nop` → **reward 0.0**

```
/logs/verifier/reward.txt: 0
ctrf.json summary: "tests": 4, "passed": 0, "failed": 4
  AssertionError: no report found at /app/report.json
```

### Proof the verifier catches a wrong solution

Injected a one-line bug into a throwaway copy of `solution/solve.py`
(the real file was never modified):

```python
"total_requests": total + 1,  # BUG: intentionally off by one
```

Re-running `harbor run -a oracle` against that copy gives **reward 0.0**:

```
../tests/test_outputs.py .F..                                    [100%]

FAILED test_outputs.py::test_total_requests_correct
AssertionError: expected total_requests=6, got 7
assert 7 == 6

1 failed, 3 passed in 0.02s
```

## Verifying locally

```bash
cd log-report
harbor run -p . --agent oracle   # expect reward 1.0
harbor run -p . --agent nop      # expect reward 0.0
```
