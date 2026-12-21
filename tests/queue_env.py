"""The queued-environment check, run against both the fake and the real spoolctl."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

# Added by Python's locale coercion and by macOS, not taken from the invoker.
PLATFORM_ENV_NAMES = {"LC_CTYPE", "__CF_USER_TEXT_ENCODING"}

EVALCTL_ENV_NAMES = {
    "EVALCTL_CASE_FILE", "EVALCTL_DIFF_FILE", "EVALCTL_OUTPUT_FILE",
    "EVALCTL_TASK_FILE", "EVALCTL_WORKSPACE",
}


def assert_queued_env_is_limited(test, cwd: Path, extra_env: dict[str, str] | None = None) -> None:
    """Check a fresh and a resumed queued run in an initialized, one-case project.

    `test` supplies the envelope/load_suite/write_suite/load_cases helpers that
    both queued-run test classes define.
    """
    case_id = test.load_cases(cwd)[0]["id"]
    suite = test.load_suite(cwd)
    suite["runner"]["argv"] = [
        sys.executable, "-c",
        "import json, os; print(json.dumps({'names': sorted(os.environ), 'allowed': os.environ.get('ALLOWED_KEY')}))",
    ]
    suite["runner"]["env_allowlist"] = ["PATH", "HOME", "ALLOWED_KEY"]
    test.write_suite(cwd, suite)
    run_dir = cwd / "evals" / "runs" / "queued-env"

    def check(args: list[str], allowed_value: str) -> None:
        test.envelope(["run", *args, "--queue", "spoolctl", "--json"], cwd, extra_env={
            **(extra_env or {}), "ALLOWED_KEY": allowed_value, "UNLISTED_KEY": "unlisted-secret"})
        seen = json.loads((run_dir / "cases" / case_id / "output.txt").read_text())
        names = set(seen["names"])
        test.assertNotIn("UNLISTED_KEY", names)
        test.assertLessEqual(names, {"PATH", "HOME", "ALLOWED_KEY"} | EVALCTL_ENV_NAMES | PLATFORM_ENV_NAMES)
        test.assertLessEqual(EVALCTL_ENV_NAMES, names)
        test.assertEqual(seen["allowed"], allowed_value)
        # The allowlisted value must reach the runner without being stored.
        databases = list(run_dir.glob(".spoolctl.db*"))
        test.assertTrue(databases)
        for path in databases:
            test.assertNotIn(allowed_value.encode(), path.read_bytes(), f"{path.name} stores an allowlisted value")

    check(["code-review", "--run-id", "queued-env"], "allowed-secret-first")

    # Put the run back to its state before any case finished, so that resume
    # must execute the case again through a new worker.
    (run_dir / "manifest.json").unlink()
    shutil.rmtree(run_dir / "cases" / case_id)
    for path in run_dir.glob(".spoolctl.db*"):
        path.unlink()
    check(["--resume", "queued-env"], "allowed-secret-resumed")
