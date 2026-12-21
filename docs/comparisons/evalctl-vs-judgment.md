---
title: evalctl vs Judgment Labs (judgeval)
description: judgeval traces agents and has Judgment's servers judge the traces, live or in test suites. evalctl checks the files an agent changed, with no account.
bucket: project
order: 24
draft: false
---

# evalctl vs Judgment Labs (judgeval)

Both tools can fail a CI job when an agent fails a test case. They grade
different things. judgeval traces your agent, and Judgment's servers run judges
on those traces, in production and in test suites. evalctl grades the files,
diffs and commands an agent left in a workspace, on your machine, with no
account. This page says which one fits your question.

**Research baseline.** Judgment Labs `JudgmentLabs/judgeval` (PyPI package
`judgeval`), main at commit
[`5285f62`](https://github.com/JudgmentLabs/judgeval/tree/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1)
(checked 2026-12-20). Every judgeval claim below links to that source. evalctl
is our tool.

## Which one to use

Use **evalctl** to check what your agent did to a workspace before merge: the
files it wrote, the diffs it made, the commands it ran and their exit codes. It
needs no account and no model API key to grade, and each run leaves one results
file you can commit.

Use **judgeval** when your agent runs in production and you want to watch it
there. It traces each run, judges label the traces, and Slack alerts fire on
the labels. Its test suites replay cases against your agent and grade the
traces with the same judges, so a fix is checked against real production cases.

## What each one is

evalctl is a single command-line tool. For each case it creates a fresh
workspace, runs your agent in it, and grades the workspace the agent left. It
runs in place and warns on every run that the runner isn't sandboxed. The agent
under test can run it itself.

judgeval is an Apache-2.0 Python SDK and CLI for the Judgment platform. It
describes itself as "an open-source Python SDK for agent improvement"
([README](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/README.md)).
You mark functions with `@Tracer.observe()`, and the SDK sends OpenTelemetry
traces to Judgment. Judges run on Judgment's servers and apply labels to those
traces. The SDK needs `JUDGMENT_API_KEY` and `JUDGMENT_ORG_ID`.

## Side by side

| Area | evalctl | judgeval (`5285f62`) |
| --- | --- | --- |
| Main job | Check an agent change before merge. | Trace an agent, judge the traces, and alert on failures in production. |
| What it grades | The workspace the agent left: files, diffs, commands, exit codes, and text. | A trace or a conversation: the spans, inputs, outputs and tool calls the agent recorded. |
| How it grades | Deterministic checks by default; an AI judge is optional and never the only check. | Prompt-based judges, or Python function judges that Judgment runs in a sandbox. |
| Where grading runs | On your machine. | On Judgment's servers. A function judge can be tried locally first. |
| Test cases | Suites and cases in your repo, added with CLI commands. | Versioned test suites stored on Judgment, played by a `run.py` in your repo. |
| CI | `evalctl run --fail-on-fail` exits 6 when a case fails. | `judgeval test run` exits 1 when a case fails and can compare with a baseline run. |
| Account | None. | A Judgment API key and organization ID. |
| Output | A run directory with a results file another machine can re-check offline. | Labels and test-run results on Judgment, plus a Markdown report in the job. |

## What judgeval does well

- **Production monitoring.** Judges score live traffic on the server, with no
  latency added to the agent, and Slack alerts fire when a judge applies a label
  ([README](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/README.md)).
  evalctl doesn't see production.
- **Replay on real traces.** You can run a judge on historical traces to check a
  fix against the cases that failed in production.
- **Test suites with CI output.** `judgeval test run` plays each suite, fails the
  job when a case fails, and with `--baseline` shows which cases changed since an
  earlier run. In GitHub Actions it records the commit and pull request
  ([test runner](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/testing/_runner.py)).
- **Python judges you can test locally.** A function judge is a Python
  `judge(example)` function. `judgeval scorer test` runs it locally under the
  same limits Judgment uses, before you upload it
  ([function judges](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/judges/function_judge.py)).
- **Canned tool results.** A test environment gives tools fixed results and
  seeds data, so a case can simulate an outage without a real one.

## What evalctl does differently

- **Grades files on disk.** evalctl checks the files and diffs the
  agent left on disk. judgeval judges what the trace recorded about the run.
- **Runs without an account.** Cases, results and grading stay on your machine.
  judgeval stores test suites on Judgment and grades there.
- **No model calls to grade.** evalctl's default checks make no model calls.
- **The agent drives it.** evalctl's commands return structured JSON with
  `--json`, so the agent under test can run a suite, read the result, and
  continue.
- **A results file another machine can re-check.** Hand the run directory to a
  second machine and it reproduces the report offline.

## Using them together

They cover different stages, and neither reads the other's results. Run evalctl
in CI to check what the agent changes in a workspace before merge. Run judgeval
in production to judge the agent's live traces, and turn the failures it finds
into test-suite cases.

## Don't say

- Don't say judgeval is closed source. The SDK is Apache-2.0.
- Don't say judgeval only uses LLM judges. Function judges are Python code.
- Don't say judgeval can't gate CI. `judgeval test run` exits 1 on a failed case.
- Don't say judgeval runs without an account. Its test runs and judges need a
  Judgment API key.
- Don't say evalctl monitors production. It doesn't.

## See also

- [All tool comparisons](/docs/comparisons/) — the full set, and which tool fits which question.
- [evalctl vs LangSmith](/docs/comparisons/evalctl-vs-langsmith/) — a local check
  that leaves a committable file, next to a hosted platform for datasets, team
  history, and production traces.
- [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/) — a local check
  that leaves a committable file, next to an open-source observability platform
  that traces an application and evaluates it.
- [evalctl vs Patronus AI](/docs/comparisons/evalctl-vs-patronus/) — scoring what an
  agent did to a workspace, next to a hosted platform whose SDK scores LLM output
  quality with managed and custom evaluators.
- [evalctl vs GitHub Actions](/docs/comparisons/evalctl-vs-github-actions/) — how
  to turn an agent run into a pass/fail check with per-case detail in CI.

## Sources

- judgeval repository, main at commit `5285f62`, 2026-12-18:
  [github.com/JudgmentLabs/judgeval](https://github.com/JudgmentLabs/judgeval/tree/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1)
- judgeval README (tracing, judges, monitoring, credentials):
  [README.md](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/README.md)
- judgeval test runner (`judgeval test run`, CI metadata):
  [src/judgeval/testing/_runner.py](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/testing/_runner.py)
- judgeval test suites and environments:
  [src/judgeval/testing/__init__.py](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/testing/__init__.py)
- judgeval function judges:
  [src/judgeval/judges/function_judge.py](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/judges/function_judge.py)
- judgeval CLI (exit codes, `scorer test`):
  [src/judgeval/cli/__init__.py](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/cli/__init__.py)
- evalctl commands and sandboxing: [Commands](/docs/commands/),
  [Security and sandboxing](/docs/security/)
