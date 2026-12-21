---
title: evalctl vs LangSmith
description: LangSmith is a hosted platform for tracing, datasets and team evaluations. evalctl runs your agent on test cases and checks the files it changed.
bucket: project
order: 10
draft: false
---

# evalctl vs LangSmith

LangSmith is LangChain's hosted platform. Your team uses it to trace an LLM
application, store datasets, and compare experiments. evalctl is a command-line tool.
It runs your agent on test cases and checks what the agent did to the files.

If you need production traces and a shared history, use LangSmith. If you need to know
whether a coding agent changed the right files, use evalctl. You can use both.

## Choose LangSmith if you want to

- trace live runs of a deployed application
- store datasets, and compare experiments over time
- have people review outputs, or compare two outputs side by side
- share all of this with a team in a dashboard

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- keep the results on your machine, with no evalctl account or server

## Side by side

| | evalctl | LangSmith |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Trace an application, and run experiments on datasets |
| What it scores | Files changed, text output, exit code | Application outputs, often against a reference answer |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Human review, code, LLM judges, or pairwise comparison |
| Where results go | A folder on your machine | Your LangSmith workspace |
| What you set up | `pip install evalctl`, then write a suite of test cases | An account and an API key |
| History | None. Each run is a separate folder. | Datasets, experiments and traces |
| Price | Free, Apache 2.0 license | Free and paid plans. Self-hosting needs the Enterprise plan. |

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

- [evalctl vs Braintrust](/docs/comparisons/evalctl-vs-braintrust/): a hosted platform for experiments on datasets
- [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/): a tracing and evaluation platform that you can self-host
- [evalctl vs W&B Weave](/docs/comparisons/evalctl-vs-weave/): evaluations and traces in Weights & Biases
- [evalctl vs Judgment Labs](/docs/comparisons/evalctl-vs-judgment/): judges for agent traces and conversations
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about LangSmith come from these pages.

- LangSmith evaluation concepts (datasets, experiments, evaluators, traces):
  [docs.langchain.com/langsmith/evaluation-concepts](https://docs.langchain.com/langsmith/evaluation-concepts)
- LangSmith self-hosted (Enterprise, Kubernetes):
  [docs.langchain.com/langsmith/self-hosted](https://docs.langchain.com/langsmith/self-hosted)
- LangSmith SDK, main at commit `55d31d2`, 2026-09-20:
  [github.com/langchain-ai/langsmith-sdk](https://github.com/langchain-ai/langsmith-sdk/tree/55d31d21d8417d55b705941cb0205fc1f6487858)
