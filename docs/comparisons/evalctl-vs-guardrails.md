---
title: evalctl vs Guardrails AI and NeMo Guardrails
description: Guardrails check LLM inputs and outputs in a live application. evalctl tests an agent before you release it, and checks which files it changed.
bucket: project
order: 21
draft: false
---

# evalctl vs Guardrails AI and NeMo Guardrails

Guardrails work while your application runs. They check each LLM input and output, and
can block or rewrite a bad one before the user sees it. evalctl works before you
release. It runs your agent on test cases and reports which cases fail.

You may need both. evalctl cannot stop a bad response in production, and a guardrail
does not test your agent before you ship it.

## Choose a guardrail if you want to

- block harmful or off-topic text in a live application
- check the format or content of each response
- control which topics and tools a chatbot may use

## Choose evalctl if you want to

- test an agent before you release a change to it
- check which files the agent changed
- fail a CI job when a test case fails

## Side by side

| | evalctl | Guardrails AI and NeMo Guardrails |
| --- | --- | --- |
| When it runs | Before release, on test cases | In production, on each request |
| What it checks | Files changed, text output, exit code | LLM input and output |
| When it finds a problem | Reports a failed case | Blocks or rewrites the text, or reports it |
| Where it runs | Your terminal or CI | Inside your application |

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

- [evalctl vs LLM-as-judge](/docs/comparisons/evalctl-vs-llm-judge/): when to use a fixed check and when to use a judge
- [evalctl vs promptfoo](/docs/comparisons/evalctl-vs-promptfoo/): prompt and model comparison from the command line
- [evalctl vs Patronus AI](/docs/comparisons/evalctl-vs-patronus/): hosted evaluators for LLM output
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about Guardrails AI and NeMo Guardrails come from these pages.

- Guardrails AI (Input/Output Guards and validators that run in your application),
  `guardrails-ai/guardrails` main at commit `06d0ff2`, 2026-09-20:
  [github.com/guardrails-ai/guardrails](https://github.com/guardrails-ai/guardrails/tree/06d0ff2c5f9bcb493d976b76f885e37e41ce845d)
- NeMo Guardrails (programmable guardrails between application code and the LLM),
  `NVIDIA-NeMo/Guardrails` `develop` at commit `54692ca`, release 0.24.1,
  2026-09-20:
  [github.com/NVIDIA-NeMo/Guardrails](https://github.com/NVIDIA-NeMo/Guardrails/tree/54692ca7fbb1d97855d8991e97dcaa6fd1a1ae16)
