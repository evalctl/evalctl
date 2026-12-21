---
title: evalctl vs GitHub Actions
description: GitHub Actions runs your jobs. evalctl tests your AI agent inside a job, and fails the job when a test case fails. Includes a workflow to copy.
bucket: project
order: 9
draft: false
---

# evalctl vs GitHub Actions

You use these together. GitHub Actions runs a job when your code changes. evalctl is a
step in that job: it runs your agent on test cases, checks the results, and fails the
job if a case fails.

GitHub Actions cannot judge an agent's work by itself. It only knows if a command
succeeded or failed.

## Example workflow

This workflow runs a suite named `bugfix` on each pull request. Change the agent
install step and the secret to match your agent.

```yaml
name: Agent tests
on: pull_request
jobs:
  agent-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install evalctl
      - run: ./install-my-agent.sh
      - run: evalctl run bugfix --run-id ci --fail-on-fail --acknowledge-unsandboxed-runner
        env:
          MY_AGENT_API_KEY: ${{ secrets.MY_AGENT_API_KEY }}
      - run: evalctl report ci --format junit > results.xml
        if: always()
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: agent-tests
          path: |
            evals/runs/ci
            results.xml
```

We tested the evalctl commands on a local machine, not this full workflow.

## What each part does

- `--fail-on-fail` makes the job fail when a case fails. Without it, evalctl reports
  the failure but exits 0, and the job passes.
- `--acknowledge-unsandboxed-runner` is required. It confirms that you know evalctl
  does not put your agent in a [sandbox](/docs/security/).
- `if: always()` saves the results even when a case fails.
- `results.xml` is in JUnit format, which many CI tools can show as a list of tests.
  It names the case and the check that failed.
- `evals/runs/ci` is the full result: the agent's output, the changed files and the
  scores. Download it, and run `evalctl report --run-dir <folder>` to read the report
  on your own machine.

## Give the agent its API key

evalctl does not pass all environment variables to your agent. By default, it passes
only `PATH` and `HOME`. Add the name of the key to `runner.env_allowlist` in the
suite's `suite.json`.

## Before you add this to CI

Your agent makes model calls on each run, so each pull request costs money. An agent
can also pass one time and fail the next. Start with a few cases that pass reliably on
your machine.

If you do not have a suite yet, start with the [quickstart](/docs/quickstart/).

## See also

- [evalctl vs pytest](/docs/comparisons/evalctl-vs-pytest/): why passing tests do not show how an agent passed them
- [evalctl vs LLM-as-judge](/docs/comparisons/evalctl-vs-llm-judge/): when to use a fixed check and when to use a judge
- [evalctl vs Braintrust](/docs/comparisons/evalctl-vs-braintrust/): a hosted platform for experiments on datasets
- [All comparisons](/docs/comparisons/)
