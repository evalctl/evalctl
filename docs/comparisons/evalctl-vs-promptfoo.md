---
title: evalctl vs promptfoo
description: promptfoo compares prompts and models, and does red teaming. evalctl runs your agent on test cases and checks which files it changed.
bucket: project
order: 2
---

# evalctl vs promptfoo

promptfoo tests prompts. You run the same prompts on several models, and it scores the
responses. It also does red teaming. evalctl tests agents. It runs your agent on a
task and checks which files it changed.

If you ship a prompt, use promptfoo. If you ship or use an agent that edits files, use
evalctl. Both are command-line tools that run on your machine.

## Choose promptfoo if you want to

- compare prompts or models side by side
- check response text with assertions or an LLM judge
- attack your own application to find safety failures (red teaming)

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- score results without a model call

## Side by side

| | evalctl | promptfoo |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Compare prompts and models, and do red teaming |
| What it scores | Files changed, text output, exit code | Mainly the text of a response |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Assertions, or a rubric that a model scores |
| Model API key | Not for scoring. Your agent may need one. | Needed for most providers |
| What you set up | `pip install evalctl`, then write a suite of test cases | Node.js and a config file with prompts and tests |
| History | None. Each run is a separate folder. | Stored results, with a viewer |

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

- [evalctl vs DeepEval](/docs/comparisons/evalctl-vs-deepeval/): ready-made metrics for LLM and RAG output
- [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/): a Python framework for model and agent evaluations
- [Braintrust alternatives](/docs/comparisons/braintrust-alternatives/): other tools, sorted by the job you need done
- [evalctl vs LLM-as-judge](/docs/comparisons/evalctl-vs-llm-judge/): when to use a fixed check and when to use a judge
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about promptfoo come from these pages.

- promptfoo repository, version 0.123.1, main at commit `d536238`, dated
  2026-09-20, checked 2026-09-20:
  [github.com/promptfoo/promptfoo](https://github.com/promptfoo/promptfoo/tree/d53623875190336fa85c383698693a06f928ad7b)
