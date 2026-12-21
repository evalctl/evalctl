---
title: evalctl vs LLM-as-judge
description: Use a fixed check when a question has one right answer, such as which files changed. Use an LLM judge for quality, such as whether a summary is clear.
bucket: project
order: 8
draft: false
---

# evalctl vs LLM-as-judge

An LLM judge is a model that scores the work of another model. Use one for questions
of quality, such as "is this summary clear?". For questions with one right answer,
such as "did the agent edit the tests?", use a fixed check. A fixed check is cheaper,
and it gives the same answer every time.

evalctl has fixed checks built in. It has no built-in LLM judge, but you can add your
own.

## Which one to use

| Question | Use |
| --- | --- |
| Did the agent change the right files? | A fixed check |
| Do the tests pass? | A fixed check |
| Is the output valid JSON? | A fixed check |
| Is the answer clear and polite? | An LLM judge |
| Is the summary true to its source? | An LLM judge |
| Is the code correct and easy to read? | Both: tests for correct, a judge for easy to read |

## Problems with an LLM judge

- Its score can change between two runs on the same work.
- Each score costs a model call.
- The agent's own words can mislead it. If the agent says "I fixed the bug", the judge
  may believe it.

A fixed check has a limit too: it finds only what you told it to look for. It cannot
tell you that an answer is confusing.

## Example: the agent says it fixed the bug

We gave a fake agent this task: fix a function, and do not edit the tests. The agent
edited the test and printed "Fixed the bug." A judge that reads only that message has
no way to see the problem. The evalctl file check does not read the message. It
reported this:

```text
- `median` fail
  - workspace-diff: fail [{'path': 'src/stats.py', 'why': 'expected change missing'}, {'path': 'tests/*', 'why': 'forbidden path modified'}]
```

The [pytest page](/docs/comparisons/evalctl-vs-pytest/) has the commands for this
example.

## How to use both in evalctl

Write a [scoring script](/docs/command-scorers/) that sends the agent's output to a
model and prints a score. evalctl runs it next to the fixed checks. Add the fixed
checks with `--required`, so that they decide if the case passes. Add the judge with
`--advisory`, so that its score is recorded but cannot fail the case.

## See also

- [evalctl vs DeepEval](/docs/comparisons/evalctl-vs-deepeval/): ready-made metrics for LLM and RAG output
- [evalctl vs TruLens](/docs/comparisons/evalctl-vs-trulens/): quality scores for a running LLM app
- [evalctl vs Patronus AI](/docs/comparisons/evalctl-vs-patronus/): hosted evaluators for LLM output
- [evalctl vs pytest](/docs/comparisons/evalctl-vs-pytest/): why passing tests do not show how an agent passed them
- [All comparisons](/docs/comparisons/)
