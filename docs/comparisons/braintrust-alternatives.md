---
title: Braintrust alternatives for evaluating agents
description: Open-source and hosted alternatives to Braintrust, sorted by the job you need done. LangSmith, Langfuse, Phoenix, Weave, DeepEval, promptfoo, evalctl.
bucket: project
order: 11.5
draft: false
---

# Braintrust alternatives for evaluating agents

To pick an alternative to Braintrust, first decide which part of Braintrust you
need. Braintrust does several jobs in one hosted platform. Most alternatives do one
or two of them. This page sorts the alternatives by job and links to a detailed
comparison for each.

**Research baseline.** Each tool's facts come from its detailed comparison page,
which pins the source repository to a commit (checked 2026-09-20). Braintrust facts
come from the [Braintrust eval SDK docs](https://www.braintrust.dev/docs/start/eval-sdk)
and [`braintrustdata/autoevals`](https://github.com/braintrustdata/autoevals).
evalctl is our tool.

## What Braintrust does

You write an `Eval()` from three parts: a dataset of inputs and expected outputs, a
task to test, and scoring functions. Braintrust records each run as an experiment,
stores it in its cloud, and shows it in a dashboard where a team can compare
versions ([eval SDK](https://www.braintrust.dev/docs/start/eval-sdk)). Scores come
from the `autoevals` library, which has code-based scorers such as `ExactMatch` and
LLM-as-judge scorers, or from scorers you write.

So Braintrust gives you four things: datasets, a scorer library, stored experiments,
and a shared dashboard. It needs an account and a Braintrust API key.

## Pick by the job you need

| You need | Look at | Why |
| --- | --- | --- |
| A hosted team platform like Braintrust, from a different vendor | LangSmith, W&B Weave | Both store datasets and experiments and show them in a shared UI. |
| The same team features, but on your own servers | Langfuse, Arize Phoenix | Both are open source and self-hostable with Docker. |
| Ready-made scorers for LLM and RAG output, run locally | DeepEval | Open source, pytest-style tests, 50+ metrics. Most metrics call an LLM judge. |
| To compare prompts and models from the command line | promptfoo | Open source (MIT) CLI. Runs prompts across providers and grades the answers. |
| Evaluations across a large dataset of tasks, in your own code | Inspect | Open source (MIT) Python framework with 200+ pre-built evaluations. |
| A local check on what a coding agent changed, with no account | evalctl | Scores files, diffs, commands and exit codes. Keeps no history or dashboard. |

## Hosted team platforms

These replace Braintrust most directly. You keep the same workflow: a dataset,
scorers, stored experiments and a dashboard for the team.

- **LangSmith**, from LangChain, stores datasets, records traces from your deployed
  application, and keeps a history of experiments in a shared dashboard. See
  [evalctl vs LangSmith](/docs/comparisons/evalctl-vs-langsmith/).
- **W&B Weave**, from Weights & Biases, runs an `Evaluation` over a `Dataset` with
  scoring functions and logs the results to the W&B platform. It needs a W&B
  account. See [evalctl vs W&B Weave](/docs/comparisons/evalctl-vs-weave/).
- **Patronus** scores LLM output with managed evaluators that run on Patronus
  infrastructure, such as factual accuracy, hallucination and PII detection, and
  tracks experiments over a dataset. See
  [evalctl vs Patronus AI](/docs/comparisons/evalctl-vs-patronus/).

## Open-source platforms you can host yourself

Choose one of these if you want a team platform but don't want your traces and
results in a vendor's cloud. Both are servers with a UI, so someone has to run them.

- **Langfuse** traces an LLM application and scores the traces with model-based,
  code-based or human evaluators. You can use Langfuse Cloud or self-host it with
  Docker. Self-hosting needs Postgres, ClickHouse, Redis and object storage. See
  [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/).
- **Arize Phoenix** traces an application step by step and scores its spans. It
  runs as a local server at `localhost:6006`, or self-hosted on Docker or
  Kubernetes. See [evalctl vs Arize Phoenix](/docs/comparisons/evalctl-vs-phoenix/).

Both put tracing first. Evaluation runs on the traces they capture. If you don't
need traces, they are more than you need.

## Open-source libraries and CLIs

These run on your machine and need no server or account. They don't give you
Braintrust's shared experiment history. Some pair with an optional cloud service.

- **DeepEval** scores the quality of LLM and RAG output: relevance, faithfulness
  to sources, hallucination and safety. You write tests in pytest style. Most of
  its metrics call an LLM judge, so a run needs a model API key by default. The
  optional Confident AI cloud adds dashboards. See
  [evalctl vs DeepEval](/docs/comparisons/evalctl-vs-deepeval/).
- **promptfoo** tests the answers a model gives. You write a config of prompts, run
  it across models and providers, and grade the answers with assertions or a model
  rubric. It also does red teaming. It needs a model API key. See
  [evalctl vs promptfoo](/docs/comparisons/evalctl-vs-promptfoo/).
- **Inspect**, from the UK AI Security Institute, is a Python framework of
  datasets, solvers and scorers. It ships over 200 pre-built evaluations and can
  run tool-using tasks in Docker sandboxes. See
  [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/).

## evalctl: a local check for agent changes

evalctl doesn't replace Braintrust, because it has no datasets, experiment history
or dashboard. It runs your agent and scores what the agent did to your workspace:
the files it wrote, the diffs it made, the commands it ran and the exit codes.

It installs with `pip`. It needs no account, no server and no model API key to
run. Each run writes one results file that you can commit, and another machine can
re-check it offline. You can run it in continuous integration next to Braintrust,
or without it. See [evalctl vs Braintrust](/docs/comparisons/evalctl-vs-braintrust/).

## Don't say

- Don't say Braintrust only uses LLM judges. `autoevals` has code-based scorers
  such as `ExactMatch`, and you can write your own.
- Don't call evalctl a replacement for Braintrust. It keeps no shared record of
  runs.
- Don't say Langfuse or Phoenix can't run locally. Both are open source and
  self-hostable. They run as servers with a UI.
- Don't say DeepEval or promptfoo need an account. Both are local and open source.
  They need a model API key for their judge-based scoring.

## See also

- [Tools for evaluating AI agents, compared](/docs/comparisons/): all comparisons,
  sorted by the question each tool answers.

## Sources

- Braintrust eval SDK (Eval, dataset/task/scores, experiments):
  [braintrust.dev/docs/start/eval-sdk](https://www.braintrust.dev/docs/start/eval-sdk)
- Braintrust `autoevals` scorers:
  [github.com/braintrustdata/autoevals](https://github.com/braintrustdata/autoevals)
- Each alternative's sources, pinned to a commit or release, are listed at the end
  of its detailed comparison page linked above.
