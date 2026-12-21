from __future__ import annotations

import concurrent.futures
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from .artifacts import (
    apply_redaction,
    diff_manifests,
    manifest,
    read_json,
    render_text_diff,
    write_json,
)
from .inferctl import capture_inferctl_preflight
from .integration_contracts import SPOOLCTL_UPGRADE_HINT
from .processes import run_process
from .redaction import redact_json
from .run_state import (
    clean_pending_case_dirs,
    terminal_marker_count,
    write_terminal_marker,
)
from .scoring import case_manifest_entry, score_case
from .spoolctl import spoolctl_binary, spoolctl_json
from .static_contract import EvalctlError


# A canceled runner dies within one spoolctl heartbeat (5 s) plus its kill grace
# (5 s). The rest is margin for a loaded machine.
SPOOLCTL_STOP_TIMEOUT_SECONDS = 30


def allowlisted_env(runner: dict[str, Any]) -> dict[str, str]:
    """The invoker's variables that the suite lets its commands see."""
    return {k: os.environ[k] for k in runner.get("env_allowlist", []) if k in os.environ}


def render_runner_arg(arg: str, env: dict[str, str]) -> str:
    for key, value in env.items():
        arg = arg.replace(f"${key}", value)
    return arg


def synthesize_case_error(suite_dir: Path, suite: dict[str, Any], case: dict[str, Any], run_dir: Path, exc: BaseException) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    warnings: list[dict[str, Any]] = []
    case_dir = run_dir / "cases" / case["id"]
    case_dir.mkdir(parents=True, exist_ok=True)
    workspace = case_dir / "workspace"
    if not workspace.exists():
        shutil.copytree(suite_dir / case["workspace"], workspace)
    input_json = case_dir / "input.json"
    task_txt = case_dir / "task.txt"
    output_file = case_dir / "output.txt"
    write_json(input_json, case)
    task_txt.write_text(case["task"])
    if case.get("diff"):
        diff_src = suite_dir / case["diff"]
        diff_file = case_dir / "input.diff"
        if not diff_file.exists():
            shutil.copyfile(diff_src, diff_file)
    before, mw = manifest(workspace)
    warnings.extend(mw)
    after, mw = manifest(workspace)
    warnings.extend(mw)
    diff = diff_manifests(before, after)
    output_file.write_text("")
    (case_dir / "runner.stdout.txt").write_text("")
    runner = suite.get("runner", {})
    max_bytes = int(runner.get("max_output_bytes") or 5 * 1024 * 1024)
    env_values = [os.environ.get(k, "") for k in runner.get("redact_env_values", [])]
    patterns = runner.get("redact_patterns", [])
    stderr, stderr_redacted = redact_json(str(exc), patterns, env_values, max_bytes)
    (case_dir / "runner.stderr.txt").write_text(stderr)
    runner_json = {"exit_code": None, "signal": None, "timed_out": False, "spawn_failed": True, "error_code": "E_RUNNER_FAILED", "duration_ms": 0,
                   "stdout_truncated": False, "stderr_truncated": False, "output_truncated": False,
                   "stdout_redacted": False, "stderr_redacted": stderr_redacted, "output_redacted": False,
                   "diagnostics_redaction_version": 1}
    write_json(case_dir / "runner.json", runner_json)
    write_json(case_dir / "workspace-before.json", before)
    write_json(case_dir / "workspace-after.json", after)
    write_json(case_dir / "workspace-diff.json", diff)
    (case_dir / "workspace.diff").write_text(render_text_diff(diff))
    scores = score_case(case, "", runner_json, after, diff, suite.get("scorers", []), case_dir=case_dir, execute=False, suite=suite)
    score_doc = {"case_id": case["id"], "status": "error", "ok": False, "scores": scores}
    write_json(case_dir / "score.json", score_doc)
    write_terminal_marker(case_dir, case["id"], "error")
    provenance_path = case_dir / "inferctl-provenance.json"
    provenance = {"inferctl": read_json(provenance_path)} if provenance_path.exists() else None
    return case_manifest_entry(case, "error", scores, provenance=provenance), warnings


def prepare_case_workspace(suite_dir: Path, suite: dict[str, Any], case: dict[str, Any], run_dir: Path,
                           timeout_override: int | None) -> dict[str, Any]:
    warnings: list[dict[str, Any]] = []
    case_dir = run_dir / "cases" / case["id"]
    case_dir.mkdir(parents=True, exist_ok=True)
    workspace = case_dir / "workspace"
    shutil.copytree(suite_dir / case["workspace"], workspace)
    input_json = case_dir / "input.json"
    task_txt = case_dir / "task.txt"
    output_file = case_dir / "output.txt"
    write_json(input_json, case)
    task_txt.write_text(case["task"])
    diff_src = suite_dir / case["diff"] if case.get("diff") else None
    diff_file = case_dir / "input.diff"
    if diff_src:
        shutil.copyfile(diff_src, diff_file)
    before, mw = manifest(workspace)
    warnings.extend(mw)
    write_json(case_dir / "workspace-before.json", before)
    runner = suite["runner"]
    timeout = int(timeout_override if timeout_override is not None else runner.get("timeout_seconds") or 300)
    max_bytes = int(runner.get("max_output_bytes") or 5 * 1024 * 1024)
    env = allowlisted_env(runner)
    eval_env = {
        "EVALCTL_CASE_FILE": str(input_json.resolve()),
        "EVALCTL_WORKSPACE": str(workspace.resolve()),
        "EVALCTL_OUTPUT_FILE": str(output_file.resolve()),
        "EVALCTL_TASK_FILE": str(task_txt.resolve()),
        "EVALCTL_DIFF_FILE": str(diff_file.resolve() if diff_src else ""),
    }
    env.update(eval_env)
    env_values = [os.environ.get(k, "") for k in runner.get("redact_env_values", [])]
    patterns = runner.get("redact_patterns", [])
    cwd = Path(render_runner_arg(runner.get("cwd") or str(workspace), eval_env))
    return {
        "suite": suite,
        "case": case,
        "case_dir": case_dir,
        "workspace": workspace,
        "output_file": output_file,
        "task_txt": task_txt,
        "diff_file": diff_file,
        "diff_src": diff_src,
        "before": before,
        "runner": runner,
        "timeout": timeout,
        "max_bytes": max_bytes,
        "env": env,
        "eval_env": eval_env,
        "env_values": env_values,
        "patterns": patterns,
        "cwd": cwd,
        "warnings": warnings,
    }


def execute_runner_in_process(prepared: dict[str, Any]) -> dict[str, Any]:
    runner = prepared["runner"]
    case = prepared["case"]
    eval_env = prepared["eval_env"]
    if runner.get("shell", False):
        cmd: str | list[str] = render_runner_arg(runner["command"], eval_env)
        shell = True
    else:
        cmd = [render_runner_arg(str(a), eval_env) for a in runner["argv"]]
        shell = False
    return run_process(
        cmd,
        shell=shell,
        cwd=prepared["cwd"],
        env=prepared["env"],
        timeout=prepared["timeout"],
        stdin_text=case["task"] if runner.get("stdin") == "task" else None,
    ).as_dict()


def normalize_runner_artifacts(prepared: dict[str, Any], runner_result: dict[str, Any]) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    warnings: list[dict[str, Any]] = []
    case_dir = prepared["case_dir"]
    output_file = prepared["output_file"]
    max_bytes = prepared["max_bytes"]
    stdout = runner_result["stdout"]
    stderr = runner_result["stderr"]
    trunc_stdout = len(stdout.encode()) > max_bytes
    trunc_stderr = len(stderr.encode()) > max_bytes
    stdout = stdout.encode()[:max_bytes].decode("utf-8", "replace")
    stderr = stderr.encode()[:max_bytes].decode("utf-8", "replace")
    stdout, red_stdout = apply_redaction(stdout, prepared["patterns"], prepared["env_values"])
    stderr, red_stderr = apply_redaction(stderr, prepared["patterns"], prepared["env_values"])
    output_truncated = False
    if output_file.exists():
        output_bytes = output_file.read_bytes()
        output_truncated = len(output_bytes) > max_bytes
        output_text = output_bytes[:max_bytes].decode("utf-8", "replace")
    else:
        output_text = stdout
    output_text, red_output = apply_redaction(output_text, prepared["patterns"], prepared["env_values"])
    output_file.write_text(output_text)
    (case_dir / "runner.stdout.txt").write_text(stdout)
    (case_dir / "runner.stderr.txt").write_text(stderr)
    error_code = "E_RUNNER_TIMEOUT" if runner_result["timed_out"] else "E_RUNNER_FAILED" if runner_result["spawn_failed"] else None
    runner_json = {"exit_code": runner_result["exit_code"], "signal": runner_result["signal"], "timed_out": runner_result["timed_out"], "spawn_failed": runner_result["spawn_failed"], "error_code": error_code, "duration_ms": runner_result["duration_ms"],
                   "stdout_truncated": trunc_stdout, "stderr_truncated": trunc_stderr, "output_truncated": output_truncated,
                   "stdout_redacted": red_stdout, "stderr_redacted": red_stderr, "output_redacted": red_output,
                   "diagnostics_redaction_version": 1}
    if trunc_stdout or trunc_stderr or output_truncated:
        warnings.append({"code": "W_OUTPUT_TRUNCATED", "message": "runner output exceeded max_output_bytes"})
    write_json(case_dir / "runner.json", runner_json)
    return output_text, runner_json, warnings


def capture_workspace_after_and_score(prepared: dict[str, Any], output_text: str, runner_json: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    warnings: list[dict[str, Any]] = []
    case = prepared["case"]
    suite = prepared["suite"]
    case_dir = prepared["case_dir"]
    after, mw = manifest(prepared["workspace"])
    warnings.extend(mw)
    diff = diff_manifests(prepared["before"], after)
    write_json(case_dir / "workspace-after.json", after)
    write_json(case_dir / "workspace-diff.json", diff)
    (case_dir / "workspace.diff").write_text(render_text_diff(diff))
    status = "error" if runner_json["timed_out"] or runner_json["spawn_failed"] else "pass"
    scores = score_case(case, output_text, runner_json, after, diff, suite.get("scorers", []), case_dir=case_dir, execute=True, suite=suite, eval_env=prepared["eval_env"])
    if any(s.get("error") for s in scores):
        status = "error"
    elif status != "error" and not all(s["ok"] for s in scores if s.get("required", True)):
        status = "fail"
    score_doc = {"case_id": case["id"], "status": status, "ok": status == "pass", "scores": scores}
    write_json(case_dir / "score.json", score_doc)
    provenance_path = case_dir / "inferctl-provenance.json"
    provenance = {"inferctl": read_json(provenance_path)} if provenance_path.exists() else None
    return case_manifest_entry(case, status, scores, provenance=provenance), warnings


def spoolctl_runner_command(prepared: dict[str, Any]) -> list[str]:
    runner = prepared["runner"]
    eval_env = prepared["eval_env"]
    if runner.get("shell", False):
        command = render_runner_arg(runner["command"], eval_env)
        if runner.get("stdin") == "task":
            command = f"exec {command} < \"$EVALCTL_TASK_FILE\""
        return ["sh", "-c", command]
    argv = [render_runner_arg(str(a), eval_env) for a in runner["argv"]]
    if runner.get("stdin") != "task":
        return argv
    wrapper = (
        "import os, subprocess, sys\n"
        "with open(os.environ['EVALCTL_TASK_FILE']) as stdin:\n"
        "    raise SystemExit(subprocess.call(sys.argv[1:], stdin=stdin))\n"
    )
    return [sys.executable, "-c", wrapper, *argv]


def spoolctl_add_case(db_path: Path, run_id: str, prepared: dict[str, Any]) -> str:
    case_id = prepared["case"]["id"]
    args = [
        "add", "--db", str(db_path), "--json", "--queue", "evalctl",
        "--key", f"{run_id}:{case_id}",
        "--tag", f"evalctl_run={run_id}",
        "--tag", f"evalctl_case={case_id}",
        "--cwd", str(prepared["cwd"]),
        "--timeout", str(prepared["timeout"]),
        "--max-retries", "0",
        "--max-crashes", "0",
    ]
    for key, value in sorted(prepared["eval_env"].items()):
        args.extend(["--env", f"{key}={value}"])
    args.append("--")
    args.extend(spoolctl_runner_command(prepared))
    data = spoolctl_json(args, timeout=3)
    job_id = str(data.get("job_id") or data.get("id") or "")
    if not job_id:
        raise EvalctlError("E_SPOOLCTL_INCOMPATIBLE", "spoolctl add did not return data.job_id", SPOOLCTL_UPGRADE_HINT, 3)
    write_json(prepared["case_dir"] / "job.json", {"job_id": job_id, "state": data.get("state", "queued")})
    return job_id


NO_ATTEMPT_MESSAGE = "spoolctl job produced no attempt; it was canceled or withdrawn before a worker ran it"


def latest_terminal_attempt(job_detail: dict[str, Any]) -> dict[str, Any] | None:
    """Return the job's last attempt, or None when the job never produced one.

    A job canceled before a worker picked it up reports an empty attempts list.
    That is an ordinary queue outcome, so it must not raise
    E_SPOOLCTL_INCOMPATIBLE, which blamed tool compatibility for a job somebody
    canceled. Only a payload with no attempts key, or a non-list there, is a
    spoolctl evalctl cannot speak to.
    """
    attempts = job_detail.get("attempts")
    if not isinstance(attempts, list):
        raise EvalctlError("E_SPOOLCTL_INCOMPATIBLE", "spoolctl show did not include attempts", SPOOLCTL_UPGRADE_HINT, 3)
    return attempts[-1] if attempts else None


def spoolctl_job_state(job_detail: dict[str, Any]) -> Any:
    """The queue's own terminal state for the job, from a `spoolctl show` payload.

    This is job.json's provenance field, and it is deliberately the job's state
    rather than the last attempt's. The job state is spoolctl's own answer to
    what became of the job; it is defined even when no attempt exists, which is
    exactly the canceled case; and it does not restate what runner.json already
    records about the execution. Its vocabulary is coarser -- done, dead,
    canceled -- because a nonzero exit, a timeout, and a spawn failure are all
    one job outcome to the queue.

    Real spoolctl nests the job under a `job` key. Reading `state` off the top
    level found nothing there and fell through to the attempt's state, which is
    a different vocabulary; the fixture emitted the job flat and hid it.
    """
    job = job_detail.get("job")
    return job.get("state") if isinstance(job, dict) else None


def runner_result_for_unrun_job() -> dict[str, Any]:
    """The result for a job that reached a terminal state without ever running.

    Classified exactly as the canceled failure_reason is: an infrastructure
    failure with no process-exit fact is what E_RUNNER_FAILED already means
    here. Deliberately does not produce the `canceled` case status. That status
    is a member of TERMINAL_CASE_STATUSES with no producer, and giving it one is
    its own contract decision, not a passenger on this fix.
    """
    return {
        "stdout": "",
        "stderr": NO_ATTEMPT_MESSAGE,
        "timed_out": False,
        "spawn_failed": True,
        "exit_code": None,
        "signal": None,
        "duration_ms": 0,
    }


def spoolctl_attempt_duration_ms(attempt: dict[str, Any]) -> int:
    """Derive a queued attempt's duration from its timestamps.

    Real spoolctl emits started_at and finished_at as epoch-second floats and
    has never emitted duration_ms. Reading duration_ms recorded 0 on every
    queued case for two releases, so there is deliberately no fallback to it.
    """
    started = attempt.get("started_at")
    finished = attempt.get("finished_at")
    usable = all(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
                 for value in (started, finished))
    return max(0, round((finished - started) * 1000)) if usable else 0


def classify_spoolctl_attempt(failure_reason: Any, exit_code: Any) -> tuple[bool, bool]:
    """Map a queued attempt's (failure_reason, exit_code) to (timed_out, spawn_failed).

    Keyed on spoolctl's failure_reason enum, which the contract >= 2 floor
    guarantees on every attempt, and never on the attempt's state. This replaced
    a state-set test and a prefix match on spoolctl's human error text. Both were
    contracts evalctl does not own: spoolctl could reword either in any release
    and evalctl would not fail loudly, it would silently reclassify a spawn
    failure as a clean exit. Do not restore the state check as a safety net --
    two sources for one fact is how they drift, and state is the source being
    retired.

    An unrecognized reason falls through to the `unknown` behavior and is never
    an error, so a sibling tool adding an enum member cannot take evalctl down.

    The two rows below that look wrong and are not: a null reason with a nonzero
    exit, and process_exit with no exit code, both land in the infrastructure
    class rather than being scored. Real spoolctl always pairs a nonzero exit
    with process_exit, so either shape is a payload contradicting its own
    contract. Conservative in the only direction that cannot manufacture a pass.
    """
    concrete_exit = isinstance(exit_code, int) and not isinstance(exit_code, bool)
    if failure_reason == "timeout":
        return True, False
    if failure_reason is None and concrete_exit and exit_code == 0:
        return False, False
    if failure_reason == "process_exit" and concrete_exit:
        return False, False
    return False, True


def runner_result_from_spoolctl_attempt(attempt: dict[str, Any], max_bytes: int) -> dict[str, Any]:
    stdout_path = attempt.get("stdout_path")
    stderr_path = attempt.get("stderr_path")
    stdout = Path(stdout_path).read_text(errors="replace") if stdout_path else ""
    # attempt["error"] is display text here, never classification input.
    stderr = Path(stderr_path).read_text(errors="replace") if stderr_path else str(attempt.get("error") or "")
    exit_code = attempt.get("exit_code")
    timed_out, spawn_failed = classify_spoolctl_attempt(attempt.get("failure_reason"), exit_code)
    return {
        "stdout": stdout,
        "stderr": stderr,
        "timed_out": timed_out,
        "spawn_failed": spawn_failed,
        "exit_code": exit_code,
        "signal": None,
        "duration_ms": spoolctl_attempt_duration_ms(attempt),
    }


def spoolctl_worker_is_alive(pid: int, db_path: Path) -> bool:
    """Whether `pid` is still a spoolctl worker on this queue, not a recycled pid."""
    try:
        result = subprocess.run(["ps", "-ww", "-p", str(pid), "-o", "command="], text=True, errors="replace",
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        # Without ps the pid alone must answer. A wrong "alive" only delays the
        # resume; a wrong "dead" lets two runners write to one case directory.
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            pass
        return True
    return str(db_path) in result.stdout


def stop_interrupted_spoolctl_jobs(run_dir: Path, run_id: str) -> None:
    """End what an interrupted queued run left behind, before its cases restart.

    The worker outlives a killed evalctl. Until it stops, its runner writes to
    the case directories that resume deletes and recreates, and `spoolctl add`
    returns its job instead of a new one because both use the same key. A job
    whose worker also died stays `running`, and spoolctl would later report it
    as a crash instead of running the case again.
    """
    db_path = run_dir / ".spoolctl.db"
    if not db_path.exists():
        return
    deadline = time.monotonic() + SPOOLCTL_STOP_TIMEOUT_SECONDS
    worker_pids: set[int] = set()
    while True:
        active = spoolctl_json(["list", "--db", str(db_path), "--json", "--queue", "evalctl",
                                "--state", "queued,running", "--limit", "0"], timeout=10).get("jobs", [])
        # Queued jobs first, so that the worker finds nothing new to claim.
        for job in sorted(active, key=lambda j: j["state"] != "queued"):
            job_id = str(job["id"])
            try:
                spoolctl_json(["cancel", "--db", str(db_path), "--json", "--running", "--yes", job_id], timeout=10)
            except EvalctlError:
                # The job can finish before the cancel. The next list tells.
                pass
            detail = spoolctl_json(["show", "--db", str(db_path), "--json", job_id], timeout=10)
            worker_pids.update(a["worker_pid"] for a in detail.get("attempts", []) if a.get("worker_pid"))
        worker_pids = {pid for pid in worker_pids if spoolctl_worker_is_alive(pid, db_path)}
        if not active and not worker_pids:
            return
        if time.monotonic() >= deadline:
            raise EvalctlError("E_RUN_BUSY", f"the spoolctl worker of interrupted run {run_id} is still running",
                               f"wait for its runner to exit, then retry: evalctl run --resume {run_id} --json", 4)
        if not active:
            time.sleep(0.2)


def execute_spoolctl_pending_cases(suite_dir: Path, suite: dict[str, Any], all_cases: list[dict[str, Any]], pending_cases: list[dict[str, Any]],
                                   completed_entries: dict[str, dict[str, Any]], run_dir: Path, run_id: str,
                                   jobs: int, timeout_override: int | None, slots: int,
                                   inferctl_context: dict[str, Any] | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    db_path = run_dir / ".spoolctl.db"
    clean_pending_case_dirs(run_dir, pending_cases)
    prepared_by_case: dict[str, dict[str, Any]] = {}
    job_ids: list[str] = []
    warnings: list[dict[str, Any]] = []
    for case in sorted(pending_cases, key=lambda c: c["id"]):
        prepared = prepare_case_workspace(suite_dir, suite, case, run_dir, timeout_override)
        if inferctl_context is not None:
            _, capture_warnings = capture_inferctl_preflight(prepared, inferctl_context)
            warnings.extend(capture_warnings)
        prepared_by_case[case["id"]] = prepared
        job_ids.append(spoolctl_add_case(db_path, run_id, prepared))
    # Jobs inherit the worker's environment, so the worker gets only what a
    # synchronous runner would. Allowlisted values must not go through
    # `spoolctl add --env`: spoolctl stores those in its database in plain text.
    #
    # Files, not pipes: a pipe breaks if evalctl is killed, and spoolctl prints
    # before it kills a canceled job's runner, so the runner would survive.
    worker_stdout = tempfile.TemporaryFile("w+", errors="replace")
    worker_stderr = tempfile.TemporaryFile("w+", errors="replace")
    worker = subprocess.Popen([spoolctl_binary(), "work", "--db", str(db_path), "--queue", "evalctl", "--slots", str(slots), "--drain"],
                              env=allowlisted_env(suite["runner"]), stdout=worker_stdout, stderr=worker_stderr)
    # Wait for the worker, not for the jobs. The worker exits when its queue is
    # settled, and the jobs never settle if it fails to start or is killed.
    worker.wait()
    worker_output = ""
    for stream in (worker_stdout, worker_stderr):
        with stream:
            stream.seek(0)
            worker_output = stream.read() or worker_output
    if worker.returncode == 4:
        raise EvalctlError("E_JOB_TRANSIENT", "spoolctl worker reported a transient failure", "retry the queued run or resume it later", 4)
    if worker.returncode < 0:
        raise EvalctlError("E_JOB_TRANSIENT", f"spoolctl worker was killed by signal {-worker.returncode}",
                           f"resume the run: evalctl run --resume {run_id} --json", 4)
    if worker.returncode != 0:
        raise EvalctlError("E_SPOOLCTL_INCOMPATIBLE", f"spoolctl worker failed: {worker_output.strip()}", "inspect spoolctl worker output", 3)
    # A worker stopped by SIGTERM exits 0 with jobs left. Then this times out,
    # which spoolctl_json reports as E_JOB_TRANSIENT.
    spoolctl_json(["wait", "--db", str(db_path), "--timeout", "1", "--json", *job_ids], allow_exit_codes={0, 6})
    entries_by_id = dict(completed_entries)
    for case in sorted(pending_cases, key=lambda c: c["id"]):
        prepared = prepared_by_case[case["id"]]
        job_doc = read_json(prepared["case_dir"] / "job.json")
        detail = spoolctl_json(["show", "--db", str(db_path), "--json", job_doc["job_id"]], timeout=3)
        attempt = latest_terminal_attempt(detail)
        if attempt is None:
            runner_result = runner_result_for_unrun_job()
        else:
            runner_result = runner_result_from_spoolctl_attempt(attempt, prepared["max_bytes"])
        output_text, runner_json, normalize_warnings = normalize_runner_artifacts(prepared, runner_result)
        warnings.extend(prepared["warnings"])
        warnings.extend(normalize_warnings)
        entry, score_warnings = capture_workspace_after_and_score(prepared, output_text, runner_json)
        warnings.extend(score_warnings)
        write_terminal_marker(prepared["case_dir"], case["id"], entry["status"])
        write_json(prepared["case_dir"] / "job.json", {"job_id": job_doc["job_id"], "state": spoolctl_job_state(detail)})
        entries_by_id[case["id"]] = entry
    case_entries = [entries_by_id[case["id"]] for case in sorted(all_cases, key=lambda c: c["id"])]
    return case_entries, warnings


def run_case(suite_dir: Path, suite: dict[str, Any], case: dict[str, Any], run_dir: Path, timeout_override: int | None,
             inferctl_context: dict[str, Any] | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    prepared = prepare_case_workspace(suite_dir, suite, case, run_dir, timeout_override)
    all_warnings = list(prepared["warnings"])
    if inferctl_context is not None:
        _, warnings = capture_inferctl_preflight(prepared, inferctl_context)
        all_warnings.extend(warnings)
    runner_result = execute_runner_in_process(prepared)
    output_text, runner_json, warnings = normalize_runner_artifacts(prepared, runner_result)
    all_warnings.extend(warnings)
    entry, warnings = capture_workspace_after_and_score(prepared, output_text, runner_json)
    all_warnings.extend(warnings)
    write_terminal_marker(prepared["case_dir"], case["id"], entry["status"])
    return entry, all_warnings


def execute_pending_cases(suite_dir: Path, suite: dict[str, Any], all_cases: list[dict[str, Any]], pending_cases: list[dict[str, Any]],
                          completed_entries: dict[str, dict[str, Any]], run_dir: Path, jobs: int,
                          timeout_override: int | None,
                          inferctl_context: dict[str, Any] | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    all_warnings: list[dict[str, Any]] = []
    case_results: dict[str, tuple[dict[str, Any], list[dict[str, Any]]]] = {}
    clean_pending_case_dirs(run_dir, pending_cases)
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as executor:
        future_to_case = {executor.submit(run_case, suite_dir, suite, case, run_dir, timeout_override, inferctl_context): case for case in sorted(pending_cases, key=lambda c: c["id"])}
        for future in concurrent.futures.as_completed(future_to_case):
            case = future_to_case[future]
            try:
                entry, warnings = future.result()
            except Exception as exc:
                try:
                    entry, warnings = synthesize_case_error(suite_dir, suite, case, run_dir, exc)
                except Exception as synth_exc:
                    if not (run_dir / "manifest.json").exists() and terminal_marker_count(run_dir) == 0:
                        shutil.rmtree(run_dir, ignore_errors=True)
                    raise EvalctlError("E_SCORER_FAILED", f"case {case['id']} failed before replayable artifacts could be written: {synth_exc}", "retry evalctl run with a fresh --run-id", 3)
            case_results[case["id"]] = (entry, warnings)
    case_entries = []
    for case in sorted(all_cases, key=lambda c: c["id"]):
        if case["id"] in completed_entries:
            entry = completed_entries[case["id"]]
            warnings: list[dict[str, Any]] = []
        else:
            entry, warnings = case_results[case["id"]]
            all_warnings.extend(warnings)
        case_entries.append(entry)
    return case_entries, all_warnings
