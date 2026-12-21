---
title: evalctl vs HUD (hud-python)
description: HUD builds environments to evaluate and train agents across models, with rewards for RL. evalctl checks an agent change on your own repo before merge.
bucket: project
order: 23
draft: false
---

# evalctl vs HUD (hud-python)

Both tools can grade what a coding agent changed, not only what it said. They
are built for different jobs. HUD packages environments and tasks so you can
evaluate many models on them and feed the rewards into RL training. evalctl
checks your agent's changes to your own repo before you merge. This page says
which one fits your question.

**Research baseline.** HUD `hud-evals/hud-python` (PyPI package `hud`), main at
commit
[`1f5de3f`](https://github.com/hud-evals/hud-python/tree/1f5de3f3006876e2c377f744978640da87f29d6d)
(checked 2026-12-20). Every HUD claim below links to that source. evalctl is our
tool.

## Which one to use

Use **evalctl** to check what your agent did to your own workspace before
merge: the files it wrote, the diffs it made, the commands it ran and their exit
codes. You add suites and cases from the command line, it needs no model API key
to grade, and each run leaves one results file you can commit.

Use **HUD** to build an environment once and run many models or harnesses
against it: coding, browser, or full computer use. Its rewards feed a GRPO or PPO
training loop, and the hud.ai platform records traces and compares models on the
same taskset.

## What each one is

evalctl is a single command-line tool. For each case it creates a fresh
workspace, runs your agent in it, and grades the workspace the agent left. It
runs in place and warns on every run that the runner isn't sandboxed. The agent
under test can run it itself.

HUD describes itself as "a platform for building RL environments for AI agents,
across coding, browser, and computer-use"
([README](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/README.md)).
The package is MIT-licensed. You write an environment and tasks in Python. A task
yields a prompt, receives the agent's answer, and yields a reward. The
environment exposes capabilities to the agent: a shell over `ssh`, tools over
`mcp`, a browser over `cdp`, or a full desktop over `rfb`. Claude Code and Codex
are built-in harnesses.

## Side by side

| Area | evalctl | HUD (`1f5de3f`) |
| --- | --- | --- |
| Main job | Check an agent change on your repo before merge. | Evaluate and train agents on packaged environments, across models. |
| What it grades | The workspace the agent left: files, diffs, commands, exit codes, and text. | Either the answer or "the state the agent left behind": tests passing, a file written, a service responding. |
| How it grades | Deterministic checks by default; an AI judge is optional and never the only check. | Python rewards, `BashGrader` (a command's exit code), `LLMJudgeGrader`, or a weighted mix. |
| Sandbox | None. evalctl runs in place and warns on every run. | The `ssh` workspace is isolated on Linux. The coding example hides the tests from the agent. |
| What you write | Suites, cases and scorers, added with CLI commands. | A Python environment and task templates. |
| Model access | Your agent command uses whatever it uses. evalctl itself calls no model to grade. | Your provider key, or `HUD_API_KEY` through the HUD gateway. `LLMJudgeGrader` uses the gateway. |
| Hosted side | None. | hud.ai records traces, runs hosted batches, and compares models. |
| Output | A run directory with a results file another machine can re-check offline. | A trace and a reward per rollout. |

## What HUD does well

- **Grading the result, with a sandbox.** HUD's coding example keeps a clean
  baseline outside the agent's workspace. After the agent finishes, it applies
  hidden tests and runs them, so the agent can't weaken the grader or read the
  reference fix
  ([coding environment](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/docs/v6/cookbooks/coding-agent.mdx)).
  evalctl has no sandbox.
- **Browser and desktop tasks.** The same environment can serve a shell, a browser or a
  full desktop over VNC. evalctl covers workspace changes only.
- **Rewards for training.** A graded rollout is a trace and a reward, which a
  GRPO or PPO loop can use directly
  ([FAQ](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/docs/v6/more/faq.mdx)).
  evalctl produces pass and fail results, not training rewards.
- **Many models on one taskset.** Run Claude, OpenAI models or any
  OpenAI-compatible endpoint against the same environment, and compare them on
  hud.ai.

## What evalctl does differently

- **Runs on your repo with CLI commands.** You add cases with
  `evalctl case add` and run `evalctl run`. There is no environment to write in
  Python and no image to build.
- **The agent drives it.** evalctl's commands return structured JSON with
  `--json`, so the
  agent under test can run a suite, read the result, and continue.
- **No model calls to grade.** evalctl's default checks make no model calls.
  HUD's `BashGrader` and Python rewards don't call a model either, but its
  `LLMJudgeGrader` goes through the HUD gateway.
- **A results file another machine can re-check.** Hand the run directory to a
  second machine and it reproduces the report offline.

## One honest caveat

HUD grades workspace state too. `BashGrader` scores a command's exit code, and
its docs list "grade the world" as one of two grading framings
([graders](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/docs/v6/reference/graders.mdx)).
Both grade state. They differ in job. HUD builds reusable environments for many
models and for training. evalctl checks one agent's changes to your repo, with no
environment to write and no image to build.

## Running locally

HUD runs locally. Its FAQ says `hud eval` needs no Docker for the quickstart and
that a provider key such as `ANTHROPIC_API_KEY` works without `HUD_API_KEY`
([FAQ](https://github.com/hud-evals/hud-python/blob/1f5de3f3006876e2c377f744978640da87f29d6d/docs/v6/more/faq.mdx)).
Sandbox isolation for the `ssh` workspace is Linux-only. The coding example needs
Linux `bwrap`, or Docker, for local runs.

## Don't say

- Don't say HUD only grades answers, or only uses LLM judges. It grades workspace
  state with `BashGrader` and hidden tests.
- Don't say HUD needs the hud.ai platform. It runs locally with a provider key.
- Don't say HUD is a benchmark. It is an SDK and platform for building
  environments; benchmarks such as SWE-bench tasks run on it.
- Don't say evalctl sandboxes the agent. It doesn't.
- Don't say evalctl produces training rewards. It produces pass and fail results
  per case.

## See also

- [All tool comparisons](/docs/comparisons/) — the full set, and which tool fits which question.
- [evalctl vs Harbor](/docs/comparisons/evalctl-vs-harbor/) — a local check
  pointed at your own repo, next to a container-based harness for benchmark runs
  at scale.
- [evalctl vs SWE-bench](/docs/comparisons/evalctl-vs-swe-bench/) — a reusable
  gate on your own repo, next to a fixed public benchmark that scores agents on
  curated GitHub issues with their own tests.
- [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/) — a single CLI the
  agent drives, next to a full framework for running models and agents across
  datasets.

## Sources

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
- evalctl commands and sandboxing: [Commands](/docs/commands/),
  [Security and sandboxing](/docs/security/)
