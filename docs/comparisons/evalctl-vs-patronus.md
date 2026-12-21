---
title: evalctl vs Patronus AI
description: Patronus is a hosted platform that scores LLM output with ready-made evaluators. evalctl runs your agent on test cases and checks the files it changed.
bucket: project
order: 12
draft: false
---

# evalctl vs Patronus AI

Patronus is a hosted platform that scores LLM output. Its ready-made evaluators look
for problems such as factual errors, hallucination and personal data. evalctl is a
command-line tool. It runs your agent on test cases and checks what the agent did to
the files.

If you need to judge the quality of generated text, use Patronus. If you need to know
whether a coding agent changed the right files, use evalctl. You can use both.

## Choose Patronus if you want to

- check text for factual accuracy, hallucination or personal data, with evaluators
  that Patronus runs
- define your own criteria for its judge
- score a dataset of outputs, and track the scores over time

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- keep the results on your machine, with no evalctl account or server

## Side by side

| | evalctl | Patronus |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Score the quality of LLM output |
| What it scores | Files changed, text output, exit code | The output for a given input |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Evaluators that Patronus runs, or your own Python code |
| Where results go | A folder on your machine | The Patronus platform |
| What you set up | `pip install evalctl`, then write a suite of test cases | `pip install patronus` and an API key |
| History | None. Each run is a separate folder. | Experiments and traces |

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
- [evalctl vs Judgment Labs](/docs/comparisons/evalctl-vs-judgment/): judges for agent traces and conversations
- [evalctl vs Braintrust](/docs/comparisons/evalctl-vs-braintrust/): a hosted platform for experiments on datasets
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about Patronus come from these pages.

- Patronus Python SDK on PyPI, version `0.1.26` (MIT), 2026-09-20:
  [pypi.org/project/patronus/0.1.26](https://pypi.org/project/patronus/0.1.26/)
- Patronus SDK documentation:
  [patronus-ai.github.io/patronus-py](https://patronus-ai.github.io/patronus-py/)
- Managed (remote) evaluators run on Patronus infrastructure:
  [patronus-ai.github.io/patronus-py/evaluations/patronus-evaluators](https://patronus-ai.github.io/patronus-py/evaluations/patronus-evaluators/)
- Custom code evaluators via the `@evaluator()` decorator:
  [patronus-ai.github.io/patronus-py/evaluations/evaluators](https://patronus-ai.github.io/patronus-py/evaluations/evaluators/)
- API key and account setup:
  [patronus-ai.github.io/patronus-py/getting-started/initialization](https://patronus-ai.github.io/patronus-py/getting-started/initialization/)
- Experiments framework (evaluators over a dataset):
  [patronus-ai.github.io/patronus-py/experiments/introduction](https://patronus-ai.github.io/patronus-py/experiments/introduction/)
