---
title: evalctl vs HUD (hud-python)
description: HUD builds environments to evaluate and train agents, including browser and desktop agents. evalctl tests your agent on your own files.
bucket: project
order: 23
draft: false
---

# evalctl vs HUD (hud-python)

HUD is a platform for building environments in which agents work, and then evaluating
or training agents in them. An environment can be a shell, a browser or a full
desktop. evalctl is a small command-line tool. It runs your agent on test cases and
checks which files it changed.

To train a model, or to test browser and desktop agents, use HUD. To test a coding
agent on your own files with little setup, use evalctl.

## Choose HUD if you want to

- test agents that use a browser or a desktop
- produce rewards for reinforcement learning
- hide the tests from the agent, in an isolated workspace
- compare many models on the same tasks

## Choose evalctl if you want to

- test your own agent on your own files
- set up a test in a few commands, with no Docker
- check which files the agent changed, with a built-in check

## Side by side

| | evalctl | HUD |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Build environments to evaluate and train agents |
| What it scores | Files changed, text output, exit code | The agent's answer, or the state it left behind |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Python rewards, a shell command, an LLM judge, or a mix |
| Sandbox | None | An isolated workspace on Linux |
| What you set up | `pip install evalctl`, then write a suite of test cases | A Python environment, tasks, and a model API key |
| Where results go | A folder on your machine | Your machine, or hud.ai |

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

- [evalctl vs Harbor](/docs/comparisons/evalctl-vs-harbor/): agent benchmarks in containers, at scale
- [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/): a Python framework for model and agent evaluations
- [evalctl vs SWE-bench](/docs/comparisons/evalctl-vs-swe-bench/): a public benchmark of real GitHub issues
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about HUD come from these pages.

- HUD repository, main at commit `1f5de3f`, 2026-12-19:
  [github.com/hud-evals/hud-python](https://github.com/hud-evals/hud-python/tree/1f5de3f3006876e2c377f744978640da87f29d6d)
- HUD README (protocol, capabilities, harnesses, deploy):
  [README.md](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/README.md)
- HUD graders (`BashGrader`, `LLMJudgeGrader`, grading framings):
  [docs/v6/reference/graders.mdx](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/docs/v6/reference/graders.mdx)
- HUD coding environment (hidden-test grading, local isolation):
  [docs/v6/cookbooks/coding-agent.mdx](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/docs/v6/cookbooks/coding-agent.mdx)
- HUD FAQ (keys, Docker, platforms, training):
  [docs/v6/more/faq.mdx](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/docs/v6/more/faq.mdx)
