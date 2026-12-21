---
title: evalctl vs DeepEval
description: DeepEval scores what an LLM app says, mostly with an LLM judge. evalctl checks which files an agent changed.
bucket: project
order: 4
draft: false
---

# evalctl vs DeepEval

DeepEval scores what an LLM application says: is the answer relevant, is it true to
its sources, is it safe? evalctl checks what an agent did: did it change the right
files, and leave the others alone?

For a chatbot or a RAG pipeline, use DeepEval. For a coding agent, use evalctl. If you
care about both the explanation and the code, use both.

## Choose DeepEval if you want to

- score answers for relevance, faithfulness, hallucination, bias or toxicity
- test the retrieval step of a RAG pipeline
- judge the plan and tool calls an agent made on the way to its answer
- write tests in Python, in the style of pytest

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- score results without a model call

## Side by side

| | evalctl | DeepEval |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Score LLM, RAG and agent output |
| What it scores | Files changed, text output, exit code | Answers, retrieved context, tool calls and traces. It does not watch the file system. |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | 50+ ready-made metrics. Most use an LLM judge. |
| Model API key | Not for scoring. Your agent may need one. | Needed for most metrics |
| What you set up | `pip install evalctl`, then write a suite of test cases | A Python package and test files |
| History | None. Each run is a separate folder. | In Confident AI, an optional cloud service |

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

## DeepEval can also use fixed checks

DeepEval does not always need a judge. Its `scorer` module has text metrics such as
ROUGE and BLEU, and its `DAGMetric` "can be fully deterministic"
([metrics](https://deepeval.com/docs/metrics-introduction)). The larger difference is
what each tool looks at: DeepEval reads the output and the trace, and evalctl reads
the changed files.

## See also

- [evalctl vs TruLens](/docs/comparisons/evalctl-vs-trulens/): quality scores for a running LLM app
- [evalctl vs promptfoo](/docs/comparisons/evalctl-vs-promptfoo/): prompt and model comparison from the command line
- [evalctl vs pytest](/docs/comparisons/evalctl-vs-pytest/): why passing tests do not show how an agent passed them
- [evalctl vs LLM-as-judge](/docs/comparisons/evalctl-vs-llm-judge/): when to use a fixed check and when to use a judge
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about DeepEval come from these pages.

- DeepEval repository, main at commit `23901cf`, 2026-09-20:
  [github.com/confident-ai/deepeval](https://github.com/confident-ai/deepeval/tree/23901cfc5fe4f61c3ca745f67748e00699d0484f)
- DeepEval introduction (framework, pytest-style, agent traces, local-first):
  [deepeval.com/docs/introduction](https://deepeval.com/docs/introduction)
- DeepEval metrics (LLM-as-a-judge default, deterministic options, test-case
  fields): [deepeval.com/docs/metrics-introduction](https://deepeval.com/docs/metrics-introduction)
