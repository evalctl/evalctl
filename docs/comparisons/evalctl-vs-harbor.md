---
title: evalctl vs Harbor
description: Harbor runs agent benchmarks at scale in containers. evalctl runs your agent on your own test cases, on your machine, with no Docker.
bucket: project
order: 3
draft: false
---

# evalctl vs Harbor

Harbor runs agent benchmarks. Each task runs in its own container, and Harbor can run
many tasks at once in the cloud. It comes from the creators of Terminal-Bench. evalctl
is a much smaller tool. It runs your agent on your own test cases, on your machine,
without containers.

For benchmarks at scale, or for an agent that you do not trust with your machine, use
Harbor. For a quick test of your own agent on your own files, use evalctl.

## Choose Harbor if you want to

- isolate each run in a container
- run hundreds of tasks in parallel on cloud sandboxes
- run standard benchmarks such as Terminal-Bench and SWE-bench
- share a task that other people can run again

## Choose evalctl if you want to

- test your own agent on your own files
- set up a test in a few commands, with no Docker
- check which files the agent changed, with a built-in check

## Side by side

| | evalctl | Harbor |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Run agent benchmarks at scale |
| What it scores | Files changed, text output, exit code | The state of the container after the agent finishes |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | A `test.sh` script for each task. An LLM judge is optional. |
| Sandbox | None | A container for each run, local or in the cloud |
| What you set up | `pip install evalctl`, then write a suite of test cases | `pip install harbor`, Docker or a cloud sandbox, and a model API key |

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

- [evalctl vs SWE-bench](/docs/comparisons/evalctl-vs-swe-bench/): a public benchmark of real GitHub issues
- [evalctl vs HUD](/docs/comparisons/evalctl-vs-hud/): environments to evaluate and train agents
- [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/): a Python framework for model and agent evaluations
- [evalctl vs Harbor ATIF](/docs/comparisons/evalctl-vs-harbor-atif/): a JSON format that records what an agent did
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about Harbor come from these pages.

- Harbor repository, main at commit `71c77fd`, 2026-09-20:
  [github.com/harbor-framework/harbor](https://github.com/harbor-framework/harbor/tree/71c77fdd119df12eb6ab56e5bc0f29bf62fad338)
- Harbor docs (tagline, sandboxes): [docs.harborframework.com](https://docs.harborframework.com/)
- Harbor verifier (`test.sh`, reward, optional judge):
  [core-concepts/tasks/verifier](https://docs.harborframework.com/core-concepts/tasks/verifier.md)
- Harbor task authoring:
  [tutorials/create-a-task](https://docs.harborframework.com/tutorials/create-a-task.md)
- LangChain's Harbor integration:
  [langchain.com/blog/unified-stack-for-evaluating-agents](https://www.langchain.com/blog/unified-stack-for-evaluating-agents)
