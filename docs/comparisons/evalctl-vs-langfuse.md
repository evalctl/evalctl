---
title: evalctl vs Langfuse
description: Langfuse is an open-source platform that traces LLM apps and scores the traces. evalctl runs your agent on test cases and checks the files it changed.
bucket: project
order: 13
draft: false
---

# evalctl vs Langfuse

Langfuse is an open-source platform that traces an LLM application and scores the
traces. You use its cloud or host it yourself. evalctl is a command-line tool. It runs
your agent on test cases and checks what the agent did to the files.

If you need to see what your application does in production, use Langfuse. If you need
to know whether a coding agent changed the right files, use evalctl. You can use both.

## Choose Langfuse if you want to

- trace model calls, retrieval and tool use in a live application
- score those traces with LLM judges, code, or human review
- share datasets and dashboards with a team
- host the platform yourself, so that traces stay on your servers

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- keep the results on your machine, with no evalctl account or server

## Side by side

| | evalctl | Langfuse |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Trace an application, and score the traces |
| What it scores | Files changed, text output, exit code | Traces, and runs on a dataset |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | LLM judges, code, or human review |
| Where results go | A folder on your machine | Langfuse Cloud, or your own server |
| What you set up | `pip install evalctl`, then write a suite of test cases | A cloud account, or a server with Postgres, ClickHouse, Redis and object storage |
| History | None. Each run is a separate folder. | Traces, scores, datasets and dashboards |

## An example evalctl test

Suppose your agent must fix a bug, and it must not touch the tests. You copy the broken
project into a test suite. Then you add one case with two rules: `src/stats.py` must
change, and nothing in `tests/` may change.

```bash
evalctl init
evalctl suite add bugfix --shell --runner-command 'my-agent < "$EVALCTL_TASK_FILE"'
cp -R broken-project evals/suites/bugfix/fixtures/median
evalctl case add bugfix --id median --workspace fixtures/median \
  --task "Fix median() for even-length lists. Do not edit the tests." \
  --expect-json '{"files_changed":["src/stats.py"],"files_forbidden":["tests/*"]}'
evalctl scorer add bugfix --name workspace-diff --required
evalctl run bugfix --run-id demo --fail-on-fail --acknowledge-unsandboxed-runner
evalctl report demo --format markdown
```

Replace `my-agent` with the command that starts your agent, and `broken-project` with
your own folder.

We ran these commands with a fake agent that cheats. It edits the test and prints "Fixed
the bug." This is the result:

```text
- `median` fail
  - workspace-diff: fail [{'path': 'src/stats.py', 'why': 'expected change missing'}, {'path': 'tests/*', 'why': 'forbidden path modified'}]
```

evalctl copies the starting files to a new folder for each case, runs your agent there,
and compares the files before and after. Other built-in checks cover the agent's text
output and exit code. For anything else, such as running your tests, you write a
[scoring script](/docs/command-scorers/).

Before you start, note two limits. Your agent runs as a normal process on your machine,
not in a [sandbox](/docs/security/). And `evalctl run` reports failed cases but still
exits 0, unless you add `--fail-on-fail`.

If your agent needs an API key from an environment variable, add the variable's name to
`runner.env_allowlist` in the suite's `suite.json`. evalctl passes only `PATH` and
`HOME` by default.

To try it, start with the [quickstart](/docs/quickstart/).

## See also

- [evalctl vs Arize Phoenix](/docs/comparisons/evalctl-vs-phoenix/): a trace viewer that also scores the traces
- [evalctl vs LangSmith](/docs/comparisons/evalctl-vs-langsmith/): a hosted platform for datasets, experiments and tracing
- [evalctl vs Braintrust](/docs/comparisons/evalctl-vs-braintrust/): a hosted platform for experiments on datasets
- [evalctl vs Judgment Labs](/docs/comparisons/evalctl-vs-judgment/): judges for agent traces and conversations
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about Langfuse come from these pages.

- Langfuse evaluation overview (traces, datasets, evaluator types):
  [langfuse.com/docs/evaluation/overview](https://langfuse.com/docs/evaluation/overview)
- Langfuse self-hosting (open source, Docker, required infrastructure):
  [langfuse.com/self-hosting](https://langfuse.com/self-hosting)
- Langfuse repository, main at commit `816e69d`, 2026-09-20:
  [github.com/langfuse/langfuse](https://github.com/langfuse/langfuse/tree/816e69d4e21fdab9c32aa3872e1583aa03050297)
