---
title: evalctl vs Arize Phoenix
description: Arize Phoenix is a server that traces LLM apps and scores each step. evalctl runs your agent on test cases and checks the files it changed.
bucket: project
order: 14
draft: false
---

# evalctl vs Arize Phoenix

Arize Phoenix traces an LLM application step by step and scores the traces. It is a
server that you run and open in a browser. evalctl is a command-line tool. It runs
your agent on test cases and checks what the agent did to the files.

If you need to see each step inside a run, use Phoenix. If you need to know whether a
coding agent changed the right files, use evalctl. You can use both.

## Choose Phoenix if you want to

- see each model call, retrieval step and tool call in a run
- score those steps with LLM judges, code, or human labels
- use evaluators from Ragas, DeepEval or Cleanlab on your traces
- host the server yourself, or run it on your laptop

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- keep the results on your machine, with no evalctl account or server

## Side by side

| | evalctl | Phoenix |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Trace an application, and score the traces |
| What it scores | Files changed, text output, exit code | Traces, and the steps inside them |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | LLM judges, code, or human labels |
| Where results go | A folder on your machine | Your Phoenix server, by default at `localhost:6006` |
| What you set up | `pip install evalctl`, then write a suite of test cases | A running Phoenix server, and an application that sends it traces |
| History | None. Each run is a separate folder. | Traces, datasets and experiments |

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

- [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/): a tracing and evaluation platform that you can self-host
- [evalctl vs LangSmith](/docs/comparisons/evalctl-vs-langsmith/): a hosted platform for datasets, experiments and tracing
- [evalctl vs TruLens](/docs/comparisons/evalctl-vs-trulens/): quality scores for a running LLM app
- [evalctl vs DeepEval](/docs/comparisons/evalctl-vs-deepeval/): ready-made metrics for LLM and RAG output
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about Phoenix come from these pages.

- Arize Phoenix docs (tracing, span evaluation, self-hosting, local server):
  [arize.com/docs/phoenix](https://arize.com/docs/phoenix)
- Phoenix repository, main at commit `767847c`, 2026-09-20:
  [github.com/Arize-ai/phoenix](https://github.com/Arize-ai/phoenix/tree/767847c3386492f9783b623cf78e3eee47d0cea3)
