"""Queued-run coverage against a real spoolctl binary.

Every other queued test in this repo drives tests/fakes.py:install_fake_spoolctl.
That fixture is built from evalctl's own expectations, so by construction it
cannot notice when the real tool's contract moves -- which is exactly how
spoolctl's CONTRACT_VERSION 1 -> 2 bump broke every queued run and stayed
undetected for nine spoolctl releases.

This module drives the installed binary instead. It skips when spoolctl is
absent so local discovery stays green, but setting EVALCTL_REQUIRE_REAL_SPOOLCTL
turns a missing or below-floor binary into a hard failure at import. CI sets it.
A job that can pass by skipping its own tests reproduces the blind spot this
module exists to close.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from evalctl import runner
from evalctl.integration_contracts import MINIMUM_SPOOLCTL_CONTRACT, MINIMUM_SPOOLCTL_VERSION
from evalctl.static_contract import EvalctlError
from evalctl.spoolctl import parse_spoolctl_contract, spoolctl_version_supported
from tests.fakes import REAL_SPOOLCTL_ATTEMPT_KEYS, REAL_SPOOLCTL_SHOW_KEYS, REAL_SPOOLCTL_TERMINAL_JOB_STATES
from tests.queue_env import assert_queued_env_is_limited

ROOT = Path(__file__).resolve().parents[1]
CMD = [sys.executable, "-m", "evalctl"]
REQUIRE_ENV = "EVALCTL_REQUIRE_REAL_SPOOLCTL"


def probe_installed_spoolctl() -> tuple[str | None, str, int | None, str]:
    """Return (binary, version, contract, skip_reason) for the spoolctl on PATH.

    Runs the binary directly rather than through evalctl.spoolctl.probe_spoolctl:
    the point is to observe what the real tool reports, not to re-assert the
    gate under test.
    """
    binary = shutil.which("spoolctl")
    if binary is None:
        return None, "", None, "spoolctl is not installed on PATH"
    try:
        result = subprocess.run([binary, "capabilities", "--json"], text=True, timeout=30,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return binary, "", None, f"spoolctl capabilities did not respond: {exc}"
    if result.returncode != 0:
        return binary, "", None, f"spoolctl capabilities exited {result.returncode}: {result.stderr.strip()}"
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        return binary, "", None, f"spoolctl capabilities emitted invalid JSON: {exc.msg}"
    data = payload.get("data") if isinstance(payload, dict) and "ok" in payload else payload
    if not isinstance(data, dict):
        return binary, "", None, "spoolctl capabilities data is not an object"
    version = str(payload.get("tool_version") or data.get("tool_version") or data.get("version") or "")
    try:
        contract = parse_spoolctl_contract(data.get("contract_version"))
    except Exception:
        return binary, version, None, f"spoolctl reported an unusable contract: {data.get('contract_version')!r}"
    if not spoolctl_version_supported(version):
        return binary, version, contract, f"spoolctl {version or '(unreported)'} is below the {MINIMUM_SPOOLCTL_VERSION} floor"
    if contract < MINIMUM_SPOOLCTL_CONTRACT:
        return binary, version, contract, f"spoolctl speaks contract {contract}, below the {MINIMUM_SPOOLCTL_CONTRACT} floor"
    return binary, version, contract, ""


SPOOLCTL_BINARY, SPOOLCTL_VERSION, SPOOLCTL_CONTRACT, SKIP_REASON = probe_installed_spoolctl()

# Record what this run actually proved. A CI log that says "ran real-spoolctl
# tests" without naming the version and contract cannot be audited later.
print(f"[real-spoolctl] binary={SPOOLCTL_BINARY} version={SPOOLCTL_VERSION or '(unreported)'} "
      f"contract={SPOOLCTL_CONTRACT} floor={MINIMUM_SPOOLCTL_VERSION}/contract>={MINIMUM_SPOOLCTL_CONTRACT} "
      f"usable={not SKIP_REASON}", file=sys.stderr, flush=True)

if SKIP_REASON and os.environ.get(REQUIRE_ENV):
    raise RuntimeError(
        f"{REQUIRE_ENV} is set, so real-spoolctl coverage must run, but it cannot: {SKIP_REASON}. "
        f"Install spoolctl>={MINIMUM_SPOOLCTL_VERSION} or unset {REQUIRE_ENV}."
    )


@unittest.skipIf(bool(SKIP_REASON), SKIP_REASON or "")
class RealSpoolctlQueueTests(unittest.TestCase):
    """Queued behaviors evalctl depends on, verified against the real binary."""

    # Deliberately a small local harness rather than a shared base class.
    # Extracting the CLI helpers out of tests/test_evalctl.py is separate work
    # and would make this module's diff a refactor instead of new coverage.
    def run_cli(self, args: list[str], cwd: Path, expect: int = 0, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        env.setdefault("EVALCTL_ACKNOWLEDGE_UNSANDBOXED_RUNNER", "1")
        if extra_env:
            env.update(extra_env)
        result = subprocess.run(CMD + args, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        self.assertEqual(result.returncode, expect, msg=f"stdout={result.stdout}\nstderr={result.stderr}")
        return result

    def envelope(self, args: list[str], cwd: Path, expect: int = 0, extra_env: dict[str, str] | None = None) -> dict:
        return json.loads(self.run_cli(args, cwd, expect, extra_env=extra_env).stdout)

    def suite_path(self, cwd: Path) -> Path:
        return cwd / "evals" / "suites" / "code-review"

    def load_suite(self, cwd: Path) -> dict:
        return json.loads((self.suite_path(cwd) / "suite.json").read_text())

    def write_suite(self, cwd: Path, suite: dict) -> None:
        (self.suite_path(cwd) / "suite.json").write_text(json.dumps(suite, indent=2, sort_keys=True) + "\n")

    def load_cases(self, cwd: Path) -> list[dict]:
        return [json.loads(line) for line in (self.suite_path(cwd) / "cases.jsonl").read_text().splitlines() if line.strip()]

    def write_cases(self, cwd: Path, cases: list[dict]) -> None:
        (self.suite_path(cwd) / "cases.jsonl").write_text(
            "\n".join(json.dumps(case, sort_keys=True, separators=(",", ":")) for case in cases) + "\n")

    def keep_first_case_only(self, cwd: Path) -> None:
        cases_path = self.suite_path(cwd) / "cases.jsonl"
        cases_path.write_text(cases_path.read_text().splitlines()[0] + "\n")

    def runner_json(self, cwd: Path, run_id: str, case_id: str) -> dict:
        return json.loads((cwd / "evals" / "runs" / run_id / "cases" / case_id / "runner.json").read_text())

    def test_real_spoolctl_meets_the_advertised_floor(self) -> None:
        # The floor evalctl advertises must be satisfiable by an installable
        # spoolctl. The previous floor, 0.4.1, was never published to PyPI.
        self.assertTrue(spoolctl_version_supported(SPOOLCTL_VERSION),
                        f"installed spoolctl {SPOOLCTL_VERSION} is below {MINIMUM_SPOOLCTL_VERSION}")
        self.assertGreaterEqual(SPOOLCTL_CONTRACT, MINIMUM_SPOOLCTL_CONTRACT)

    def test_capabilities_reports_the_real_spoolctl(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            caps = self.envelope(["capabilities", "--json"], cwd)
            spool = caps["data"]["integrations"]["spoolctl"]
            self.assertTrue(spool["available"])
            self.assertEqual(spool["version"], SPOOLCTL_VERSION)
            self.assertEqual(spool["contract_version"], SPOOLCTL_CONTRACT)
            self.assertEqual(spool["minimum_version"], MINIMUM_SPOOLCTL_VERSION)
            self.assertEqual(spool["minimum_contract"], MINIMUM_SPOOLCTL_CONTRACT)

    def test_doctor_reports_real_spoolctl_healthy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            spool = self.envelope(["doctor", "--component", "spoolctl", "--json"], cwd)["data"]["components"]["spoolctl"]
            self.assertEqual(spool["state"], "healthy")
            self.assertEqual(spool["observed"]["version"], SPOOLCTL_VERSION)
            self.assertEqual(spool["observed"]["contract_version"], SPOOLCTL_CONTRACT)

    def test_queued_and_in_process_runs_agree_on_report_hash(self) -> None:
        # The queue must move where the runner executes and nothing else. A
        # queued run whose report differs from the synchronous one would make
        # results incomparable across execution modes.
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            sync = self.envelope(["run", "code-review", "--run-id", "real-sync", "--json"], cwd)
            queued = self.envelope(["run", "code-review", "--run-id", "real-queued", "--queue", "spoolctl", "--json"], cwd)
            self.assertEqual(queued["data"]["report_hash"], sync["data"]["report_hash"])
            self.assertEqual(queued["data"]["run"]["status_counts"], sync["data"]["run"]["status_counts"])

    def test_real_show_envelope_and_attempt_field_set_still_match_the_fake(self) -> None:
        # Half of a two-sided drift check. tests/test_evalctl.py asserts the
        # fake's show payload matches REAL_SPOOLCTL_SHOW_KEYS and its attempts
        # match REAL_SPOOLCTL_ATTEMPT_KEYS; this asserts the real binary does
        # too. Either side moving fails a test, instead of the fixture quietly
        # teaching evalctl a shape spoolctl does not emit. The envelope was
        # added to this check after the fake's flat job dict hid a read of the
        # job state that never worked against the real tool.
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            self.envelope(["run", "code-review", "--run-id", "real-fields", "--queue", "spoolctl", "--json"], cwd)
            db = cwd / "evals" / "runs" / "real-fields" / ".spoolctl.db"
            job_ids = [json.loads(path.read_text())["job_id"] for path in sorted((cwd / "evals" / "runs" / "real-fields").glob("cases/*/job.json"))]
            self.assertTrue(job_ids, "queued run wrote no per-case job.json")
            for job_id in job_ids:
                detail = json.loads(subprocess.run(
                    [SPOOLCTL_BINARY, "show", "--db", str(db), "--json", job_id],
                    text=True, timeout=30, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout)
                payload = detail.get("data") or detail
                self.assertEqual(set(payload), set(REAL_SPOOLCTL_SHOW_KEYS))
                self.assertIn(payload["job"]["state"], REAL_SPOOLCTL_TERMINAL_JOB_STATES)
                attempts = payload["attempts"]
                self.assertTrue(attempts, f"real spoolctl reported no attempts for job {job_id}")
                for attempt in attempts:
                    self.assertEqual(set(attempt), set(REAL_SPOOLCTL_ATTEMPT_KEYS))
                    self.assertNotIn("duration_ms", attempt)

    def test_queued_case_records_the_real_elapsed_duration(self) -> None:
        # The one assertion that would have caught every queued case recording
        # duration_ms: 0. Fake coverage could not: the fake is what diverged,
        # emitting a duration_ms field the real tool has never emitted. Report
        # hash parity could not either -- duration_ms is absent from the report
        # projection, and the buggy queued run reproduced the correct hash.
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            self.keep_first_case_only(cwd)
            case_id = self.load_cases(cwd)[0]["id"]
            suite = self.load_suite(cwd)
            suite["runner"]["argv"] = [sys.executable, "-c", "import time; time.sleep(0.5)"]
            self.write_suite(cwd, suite)

            self.envelope(["run", "code-review", "--run-id", "real-duration", "--queue", "spoolctl", "--json"], cwd)
            duration_ms = self.runner_json(cwd, "real-duration", case_id)["duration_ms"]

            # Fixed bounds, not a comparison against the in-process timing. A
            # relative check drifts with timer noise and is too loose to fail if
            # a hard-coded zero were ever swapped for a hard-coded small
            # constant. The in-process value below is a diagnostic only.
            self.envelope(["run", "code-review", "--run-id", "real-duration-sync", "--json"], cwd)
            in_process_ms = self.runner_json(cwd, "real-duration-sync", case_id)["duration_ms"]
            self.assertGreaterEqual(duration_ms, 400, f"queued duration {duration_ms}ms; in-process was {in_process_ms}ms")
            self.assertLess(duration_ms, 10000, f"queued duration {duration_ms}ms; in-process was {in_process_ms}ms")

    def test_real_canceled_job_reports_no_attempts_and_is_not_an_incompatibility(self) -> None:
        # Pins the payload the fix is built on. evalctl's own drain loop cannot
        # be made to lose the cancel race on demand, so the job is queued and
        # canceled through spoolctl directly, and the real show payload is fed
        # to the same function the queued path calls.
        def spoolctl(*args: str) -> dict:
            result = subprocess.run([SPOOLCTL_BINARY, *args], text=True, timeout=30,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            payload = json.loads(result.stdout)
            return payload.get("data") or payload

        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "cancel.db"
            added = spoolctl("add", "--db", str(db), "--json", "--", sys.executable, "-c", "pass")
            job_id = str(added["job_id"])
            canceled = spoolctl("cancel", "--db", str(db), "--json", job_id)
            self.assertEqual(canceled["state"], "canceled")
            self.assertFalse(canceled["was_running"], "job was already running; the cancel did not land pre-execution")

            detail = spoolctl("show", "--db", str(db), "--json", job_id)
            self.assertEqual(detail["attempts"], [], "real spoolctl no longer reports a canceled job with zero attempts")
            self.assertIsNone(runner.latest_terminal_attempt(detail))

            result = runner.runner_result_for_unrun_job()
            self.assertTrue(result["spawn_failed"])
            self.assertFalse(result["timed_out"])

    def test_queued_run_records_queue_provenance_in_the_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            self.envelope(["run", "code-review", "--run-id", "real-provenance", "--queue", "spoolctl", "--json"], cwd)
            run_dir = cwd / "evals" / "runs" / "real-provenance"
            manifest = json.loads((run_dir / "manifest.json").read_text())
            self.assertEqual(manifest["queue"]["backend"], "spoolctl")
            self.assertEqual(manifest["queue"]["db"], ".spoolctl.db")
            self.assertTrue((run_dir / ".spoolctl.db").exists())
            job_docs = sorted(run_dir.glob("cases/*/job.json"))
            self.assertTrue(job_docs, "queued run wrote no per-case job.json")
            for path in job_docs:
                job = json.loads(path.read_text())
                self.assertTrue(job["job_id"])
                # "done", not "succeeded". This asserted the attempt's state
                # until evalctl-show-envelope-shape-bk9: the read of the job's
                # own state looked at the top level of the show payload, where
                # real spoolctl does not put it, and fell through to the
                # attempt. job.json records the queue's verdict on the job.
                self.assertEqual(job["state"], "done")

    def test_queued_nonzero_runner_exit_is_scored_not_an_infrastructure_error(self) -> None:
        # A failing task and broken infrastructure are different outcomes.
        # Reporting the former as the latter silently corrupts eval results
        # instead of failing loudly, so this stays pinned against the real
        # queue's own exit-code reporting.
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            self.keep_first_case_only(cwd)
            case_id = self.load_cases(cwd)[0]["id"]
            suite = self.load_suite(cwd)
            suite["runner"]["argv"] = [sys.executable, "-c", "import sys; sys.exit(7)"]
            suite["scorers"] = [{"name": "exit-code", "required": True}]
            self.write_suite(cwd, suite)
            cases = self.load_cases(cwd)
            cases[0]["expect"] = {"exit_code": 7}
            self.write_cases(cwd, cases)

            nonzero = self.envelope(["run", "code-review", "--run-id", "real-nonzero", "--queue", "spoolctl", "--json"], cwd)
            self.assertTrue(nonzero["data"]["run"]["ok"])
            self.assertEqual(nonzero["data"]["run"]["status_counts"].get("error", 0), 0)
            runner_json = self.runner_json(cwd, "real-nonzero", case_id)
            self.assertEqual(runner_json["exit_code"], 7)
            self.assertIsNone(runner_json["error_code"])

    def test_queued_runner_timeout_maps_to_runner_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            self.keep_first_case_only(cwd)
            case_id = self.load_cases(cwd)[0]["id"]
            suite = self.load_suite(cwd)
            suite["runner"]["argv"] = [sys.executable, "-c", "import time; time.sleep(30)"]
            suite["runner"]["timeout_seconds"] = 1
            self.write_suite(cwd, suite)

            timeout = self.envelope(["run", "code-review", "--run-id", "real-timeout", "--queue", "spoolctl", "--json"], cwd)
            self.assertEqual(timeout["data"]["run"]["status_counts"]["error"], 1)
            self.assertEqual(self.runner_json(cwd, "real-timeout", case_id)["error_code"], "E_RUNNER_TIMEOUT")

    def test_queued_spawn_failure_maps_to_runner_failed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            self.keep_first_case_only(cwd)
            case_id = self.load_cases(cwd)[0]["id"]
            suite = self.load_suite(cwd)
            suite["runner"]["argv"] = ["evalctl-no-such-runner-binary"]
            self.write_suite(cwd, suite)

            spawn = self.envelope(["run", "code-review", "--run-id", "real-spawn", "--queue", "spoolctl", "--json"], cwd)
            self.assertEqual(spawn["data"]["run"]["status_counts"]["error"], 1)
            self.assertEqual(self.runner_json(cwd, "real-spawn", case_id)["error_code"], "E_RUNNER_FAILED")

    def test_queued_stdin_task_wrapper_delivers_the_task(self) -> None:
        # Queued runs cannot pipe stdin into a job, so evalctl wraps the runner
        # in a shim that reopens EVALCTL_TASK_FILE. The shim only works if the
        # real queue passes argv and env through unmodified.
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["suite", "add", "stdin-demo", "--runner-argv", f"{sys.executable} $EVALCTL_WORKSPACE/r.py", "--json"], cwd)
            suite_dir = cwd / "evals" / "suites" / "stdin-demo"
            fixture = suite_dir / "fixtures" / "x"
            fixture.mkdir(parents=True)
            (fixture / "r.py").write_text(
                "from pathlib import Path\nimport os, sys\n"
                "Path(os.environ['EVALCTL_OUTPUT_FILE']).write_text(sys.stdin.read())\n"
            )
            suite = json.loads((suite_dir / "suite.json").read_text())
            suite["runner"]["stdin"] = "task"
            (suite_dir / "suite.json").write_text(json.dumps(suite, indent=2, sort_keys=True) + "\n")
            self.envelope(["case", "add", "stdin-demo", "--id", "x", "--task", "hello stdin",
                           "--workspace", "fixtures/x", "--expect-json", '{"exact":"hello stdin"}', "--json"], cwd)
            self.envelope(["scorer", "add", "stdin-demo", "--name", "exact", "--required", "--json"], cwd)

            stdin_run = self.envelope(["run", "stdin-demo", "--run-id", "real-stdin", "--queue", "spoolctl", "--json"], cwd)
            self.assertTrue(stdin_run["data"]["run"]["ok"])
            self.assertEqual(self.runner_json(cwd, "real-stdin", "x")["exit_code"], 0)

    def test_queued_runner_sees_only_allowlisted_variables(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            self.keep_first_case_only(cwd)
            assert_queued_env_is_limited(self, cwd)

    def test_interrupted_queued_run_resumes_and_keeps_the_report_hash(self) -> None:
        # The worker outlives evalctl and still runs the case when resume starts.
        self.check_interrupted_resume(kill_worker=False)

    def test_queued_run_resumes_after_the_worker_dies_too(self) -> None:
        # As after a reboot: the queue still says `running`, but nothing runs.
        self.check_interrupted_resume(kill_worker=True)

    def test_worker_that_cannot_start_fails_the_run(self) -> None:
        self.check_lost_worker("echo cannot start >&2; exit 1", 3, "E_SPOOLCTL_INCOMPATIBLE", "cannot start")

    def test_killed_worker_fails_the_run(self) -> None:
        self.check_lost_worker("kill -9 $$", 4, "E_JOB_TRANSIENT", "killed by signal 9")

    def test_worker_stopped_before_its_queue_settles_fails_the_run(self) -> None:
        # Real spoolctl exits 0 on SIGTERM and leaves the other jobs queued.
        self.check_lost_worker(f'"{SPOOLCTL_BINARY}" "$@" & sleep 1; kill -TERM $!; wait $!; exit $?', 4, "E_JOB_TRANSIENT", "")

    def check_lost_worker(self, work: str, expect: int, code: str, message: str) -> None:
        # Each of these once made evalctl wait forever for jobs that no worker
        # would run. The failed run must also resume without a wait for the TTL.
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)
            for path in self.suite_path(cwd).glob("fixtures/*/runner.py"):
                path.write_text("import time; time.sleep(2)\n" + path.read_text())
            reference = self.envelope(["run", "code-review", "--run-id", "reference", "--json"], cwd)
            wrapper = cwd / "bin" / "spoolctl"
            wrapper.parent.mkdir()
            wrapper.write_text(f'#!/bin/sh\nif [ "$1" = work ]; then {work}; fi\nexec "{SPOOLCTL_BINARY}" "$@"\n')
            wrapper.chmod(0o755)
            failed = self.envelope(["run", "code-review", "--run-id", "lost", "--queue", "spoolctl", "--json"], cwd, expect,
                                   extra_env={"PATH": str(wrapper.parent) + os.pathsep + os.environ["PATH"]})
            self.assertEqual(failed["errors"][0]["code"], code)
            self.assertIn(message, failed["errors"][0]["message"])
            resumed = self.envelope(["run", "--resume", "lost", "--json"], cwd)
            self.assertEqual(resumed["data"]["report_hash"], reference["data"]["report_hash"])

    def test_resume_stops_waiting_for_a_worker_that_does_not_exit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            run_dir = Path(td)
            db = str(run_dir / ".spoolctl.db")
            subprocess.run(["spoolctl", "add", "--db", db, "--queue", "evalctl", "--", "sleep", "3"],
                           check=True, stdout=subprocess.DEVNULL)
            worker = subprocess.Popen(["spoolctl", "work", "--db", db, "--queue", "evalctl", "--drain"],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                deadline = time.time() + 30
                while time.time() < deadline and not list(run_dir.glob("output/*/*/stdout")):
                    time.sleep(0.05)
                with mock.patch.object(runner, "SPOOLCTL_STOP_TIMEOUT_SECONDS", 0):
                    with self.assertRaises(EvalctlError) as caught:
                        runner.stop_interrupted_spoolctl_jobs(run_dir, "stuck")
                self.assertEqual((caught.exception.error["code"], caught.exception.exit_code), ("E_RUN_BUSY", 4))
                # With the normal limit, a retry waits for the same worker.
                runner.stop_interrupted_spoolctl_jobs(run_dir, "stuck")
            finally:
                worker.kill()
                worker.wait()

    def check_interrupted_resume(self, *, kill_worker: bool) -> None:
        # A queued run killed mid-flight must be resumable into the same run id
        # with a report identical to an uninterrupted queued run, or crash
        # recovery silently produces a different result than the original.
        with tempfile.TemporaryDirectory() as td:
            cwd = Path(td)
            self.envelope(["init", "--json"], cwd)

            slow_runner = (
                "import json, os, time\n"
                "from pathlib import Path\n"
                "case = json.loads(Path(os.environ['EVALCTL_CASE_FILE']).read_text())\n"
                "if case['id'] == os.environ.get('SLEEP_CASE'):\n"
                "    Path(os.environ['EVALCTL_OUTPUT_FILE']).with_name('pids').write_text(f'{os.getppid()} {os.getpid()}\\n')\n"
                "    time.sleep(30)\n"
                "text = 'bounds check\\n' if case['id'] == 'cr-fail' else 'null dereference src/app.py:7\\n'\n"
                "Path(os.environ['EVALCTL_OUTPUT_FILE']).write_text(text)\n"
                "Path('review.md').write_text(text)\n"
            )
            suite = self.load_suite(cwd)
            suite["runner"]["env_allowlist"] = sorted(set(suite["runner"].get("env_allowlist", [])) | {"SLEEP_CASE"})
            self.write_suite(cwd, suite)
            for case in self.load_cases(cwd):
                (self.suite_path(cwd) / "fixtures" / case["id"] / "runner.py").write_text(slow_runner)

            # The reference is taken against the same suite and runners the
            # interrupted run will use, so a hash difference can only come from
            # the interruption itself.
            reference = self.envelope(["run", "code-review", "--run-id", "real-reference", "--queue", "spoolctl", "--json"], cwd)

            env = os.environ.copy()
            env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
            env["SLEEP_CASE"] = "cr-pass"
            # This run is launched directly, bypassing the envelope() helper that
            # normally supplies the acknowledgment, so the exit-2 runner-safety
            # gate would refuse it before it ever creates the queue database.
            env.setdefault("EVALCTL_ACKNOWLEDGE_UNSANDBOXED_RUNNER", "1")
            proc = subprocess.Popen(
                CMD + ["run", "code-review", "--run-id", "real-resume", "--queue", "spoolctl",
                       "--reservation-ttl", "1", "--json"],
                cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            run_dir = cwd / "evals" / "runs" / "real-resume"
            deadline = time.time() + 60
            pids_path = run_dir / "cases" / "cr-pass" / "pids"
            while time.time() < deadline and not (pids_path.exists() and pids_path.read_text().endswith("\n")):
                time.sleep(0.1)
            self.assertTrue(pids_path.exists(), "the queued runner never started")
            worker_pid, runner_pid = map(int, pids_path.read_text().split())
            proc.kill()
            proc.communicate(timeout=60)
            if kill_worker:
                os.kill(worker_pid, signal.SIGKILL)
                os.kill(runner_pid, signal.SIGKILL)

            # Without this the test could pass on a run that had already
            # finished, proving nothing about resume.
            case_ids = {case["id"] for case in self.load_cases(cwd)}
            terminal = {path.parent.name for path in run_dir.glob("cases/*/state.json")}
            self.assertTrue(case_ids - terminal, "the run finished before it was interrupted")
            self.assertTrue((run_dir / "run.json").exists(), "interrupted queued run left no durable run metadata")

            # The reservation must expire before --resume will reclaim it.
            time.sleep(2)
            for case in self.load_cases(cwd):
                (self.suite_path(cwd) / "fixtures" / case["id"] / "runner.py").write_text(
                    slow_runner.replace("time.sleep(30)", "pass"))
            resumed = self.envelope(["run", "--resume", "real-resume", "--queue", "spoolctl", "--json"], cwd)
            self.assertEqual(resumed["data"]["run_id"], "real-resume")
            self.assertEqual(resumed["data"]["report_hash"], reference["data"]["report_hash"])
            # The interrupted runner must be gone, or it could still write to the
            # case directory after the resumed run is scored.
            with self.assertRaises(ProcessLookupError):
                os.kill(runner_pid, 0)


if __name__ == "__main__":
    unittest.main()
