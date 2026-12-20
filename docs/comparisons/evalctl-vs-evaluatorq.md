---
title: evalctl vs evaluatorq (Orq.ai)
description: evaluatorq scores agent outputs, red-teams agents and simulates users. evalctl grades what a coding agent changed in a workspace, with fixed checks.
bucket: project
order: 22
draft: false
---

# evalctl vs evaluatorq (Orq.ai)

Both tools test AI agents locally, and both can run a coding agent such as
Claude Code. They answer different questions. evaluatorq asks whether the
agent's replies are good, safe and hold up over a conversation. evalctl asks
whether the agent changed the workspace correctly. This page says which one fits
your question.

**Research baseline.** evaluatorq `orq-ai/evaluatorq`, main at commit
[`ba34ff0`](https://github.com/orq-ai/evaluatorq/tree/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80)
(checked 2026-12-20). Every evaluatorq claim below links to that source. evalctl
is our tool.

## Which one to use

Use **evalctl** to check what your agent did to your own workspace: the files it
wrote, the diffs it made, the commands it ran and their exit codes. Its default
checks are deterministic, it needs no model API key to grade, and each run leaves
one results file you can commit.

Use **evaluatorq** to score what your agent says. It compares outputs against a
dataset, attacks the agent with OWASP-mapped red-team prompts, and runs a
simulated user against it for many turns. It is a Python library, and it can send
results to the Orq.ai platform if you add a key.

## What each one is

evalctl is a single command-line tool. For each case it creates a fresh
workspace, runs your agent in it, and grades the workspace the agent left. It
runs in place and warns on every run that the runner isn't sandboxed. The agent
under test can run it itself.

evaluatorq is "an evaluation framework library for Python"
([pyproject](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/pyproject.toml)),
MIT-licensed. You write jobs and evaluators in Python and call `evaluatorq()`.
The package also installs a CLI, `eq`, for red teaming, simulation and a local
dashboard. The README says local evaluation needs no API key and no account, and
that "nothing leaves your machine unless you opt into the Orq platform"
([README](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/README.md)).

## Side by side

| Area | evalctl | evaluatorq (`ba34ff0`) |
| --- | --- | --- |
| What it scores | The workspace the agent left: files, diffs, commands, exit codes, and text. | The agent's outputs and conversations. |
| How it grades | Deterministic checks by default; an AI judge is optional and never the only check. | Your choice of evaluators: string checks (`exact_match`, `string_contains`), Python functions, and LLM judges. Red teaming and simulation grade with LLM judges. |
| Coding agents | Runs your agent command once per case in a fresh workspace. | `CodingAgentTarget` runs Claude Code, Codex CLI or OpenCode, on the host or in Docker. |
| Adversarial testing | None. | Red teaming across OWASP Agentic and LLM Top 10 categories. |
| Multi-turn testing | None. | A simulated user plays personas and scenarios over many turns. |
| Model API key to run | Not needed to grade. | Not needed for string evaluators. Red teaming and simulation need an OpenAI or Anthropic key, or Orq. |
| Shape | One command-line tool. | A Python library with a CLI (`eq`) and a local dashboard. |
| Hosted side | None. | Optional upload to the Orq.ai platform with `ORQ_API_KEY`. |

## What evaluatorq does well

- **Red teaming.** evaluatorq picks attack strategies per vulnerability, runs
  them, and judges each response with an evaluator written for that
  vulnerability. The README lists 19 OWASP categories and 45 attack strategies
  ([README](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/README.md)).
  evalctl has no adversarial testing.
- **Multi-turn simulation.** A user-simulator LLM plays a persona with a goal,
  and a judge LLM scores each conversation. This catches failures that appear
  only after several turns. evalctl tests one task per case.
- **Comparing agent versions.** Run two jobs over the same dataset and read one
  table that says which one to ship.
- **Running real coding agents.** `CodingAgentTarget` starts Claude Code, Codex
  CLI or OpenCode from a temp folder or a copy of your project, with your own
  provider key by default
  ([coding agent guide](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/docs/coding-agent-targets.md)).

## What evalctl does differently

- **It grades the workspace, not the reply.** evalctl checks the files, diffs,
  commands and exit codes the agent produced. evaluatorq's evaluators score the
  agent's response. For coding agents, its guide says to keep the work folder
  with `keep_workdir=True` "for an external scorer", or to see "what the agent
  actually changed". We found no built-in evaluator that reads that folder.
- **Fixed checks, no model key.** evalctl's default checks give the same result
  every time and make no model calls. evaluatorq's string evaluators are also
  deterministic, but its red-team and simulation results come from LLM judges.
- **One command, no container image.** evalctl runs as one command. You don't
  write Python jobs or build an image. evaluatorq's container mode needs an
  image that you build with `eq coding-agent build-image`.
- **A results file another machine can re-check.** Hand the run directory to a
  second machine and it reproduces the report offline.

## Using them together

They test different things, so they can run side by side. Run evalctl before
merge to check that the agent's code changes are correct. Run evaluatorq to
attack the agent and to test long conversations. evalctl does not read an
evaluatorq run, and evaluatorq does not read an evalctl run.

## Don't say

- Don't say evaluatorq needs the Orq.ai platform. Local evaluation needs no
  account; upload is optional.
- Don't say evaluatorq only uses LLM judges. It has string evaluators and accepts
  Python functions.
- Don't say evaluatorq can't run coding agents. `CodingAgentTarget` runs Claude
  Code, Codex CLI and OpenCode.
- Don't say evalctl red-teams agents or simulates users. It does neither.
- Don't say evalctl can grade a folder that evaluatorq kept. evalctl runs the
  agent itself in a fresh workspace per case.

## See also

- [All tool comparisons](/docs/comparisons/) — the full set, and which tool fits which question.
- [evalctl vs DeepEval](/docs/comparisons/evalctl-vs-deepeval/) — scoring what an
  agent did to a workspace, next to scoring the quality of an LLM or RAG
  application's outputs.
- [evalctl vs promptfoo](/docs/comparisons/evalctl-vs-promptfoo/) — scoring what an
  agent did, next to scoring the text a model returned.
- [evalctl vs Harbor](/docs/comparisons/evalctl-vs-harbor/) — a local check
  pointed at your own repo, next to a container-based harness for benchmark runs
  at scale.

## Sources

- evaluatorq repository, main at commit `ba34ff0`, 2026-12-20:
  [github.com/orq-ai/evaluatorq](https://github.com/orq-ai/evaluatorq/tree/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80)
- evaluatorq README (local use, red teaming, simulation, CLI, configuration):
  [README.md](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/README.md)
- evaluatorq coding agent guide (launchers, container mode, `keep_workdir`):
  [docs/coding-agent-targets.md](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/docs/coding-agent-targets.md)
- evaluatorq evaluators (`exact_match`, `string_contains`):
  [src/evaluatorq/evaluators.py](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/src/evaluatorq/evaluators.py)
- evaluatorq custom scorer functions:
  [docs/evaluation-reference.md](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/docs/evaluation-reference.md)
- evalctl commands and runner environment: [Commands](/docs/commands/),
  [Security and sandboxing](/docs/security/)
