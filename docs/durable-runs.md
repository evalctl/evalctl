---
title: Durable runs and resume
description: How run.json, per-case state markers, and TTL reservations make interrupted runs reconstructable.
bucket: concepts
order: 1
---

# Durable runs and resume

A run is designed to survive a killed process. evalctl writes durable metadata
before and during execution so an interrupted run can be reconstructed and
finished without redoing completed work.

## What gets written

- **`run.json`** — written once, before any case executes. It snapshots the suite
  and the run parameters.
- **`cases/<case_id>/state.json`** — a terminal marker written **only after** the
  case's report artifacts are complete.
- **`manifest.json`** — finalized from that durable state.

Because a case is only marked terminal once its artifacts are whole, a resume can
trust the marker: a case is either fully done or not counted.

## Resume

```bash
evalctl run --resume <run-id> --acknowledge-unsandboxed-runner --json
```

Resume re-executes local runner code, so it needs the invoker's acknowledgment
(`--acknowledge-unsandboxed-runner` or `EVALCTL_ACKNOWLEDGE_UNSANDBOXED_RUNNER=1`)
just like a fresh run, or it refuses with exit `2`.

Resume reuses the original suite snapshot and run parameters from `run.json`,
skips terminal cases, deletes partial unfinished case directories, executes only
the remainder, and finalizes the **original** run id.

A killed [queued run](/docs/spoolctl-queue/) can leave its spoolctl worker
running. Resume first cancels the jobs of that worker and waits for it to exit,
usually less than 10 seconds. If the worker is still running after 30 seconds,
resume returns `E_RUN_BUSY`. Retry later.

## Reservations

Concurrency safety is a liveness file, not a lock server. Each run holds a
`.reservation.json` with a TTL and a background heartbeat:

- A **live** reservation makes a competing `run` or `run --resume` return
  `E_RUN_BUSY` (retryable, exit `4`).
- A **stale** reservation is reclaimed by an explicit `--resume`, which emits
  `W_RESERVATION_RECLAIMED`.

No daemon or lock server is required.

evalctl does not check whether the process is still alive. A run that
ends with an error releases its reservation, so you can resume it at once. After a
killed run, `run --resume` returns `E_RUN_BUSY` until the reservation expires. The default
TTL is 3600 seconds, so the wait can be up to one hour. To shorten it, start the
run with a lower TTL:

```bash
evalctl run demo --reservation-ttl 60 --acknowledge-unsandboxed-runner --json
```

## Inspecting run state

```bash
evalctl jobs list --json
evalctl jobs get <run-id> --json
evalctl jobs prune --yes --json
```

`jobs` inspects completed, running, stale, and orphaned local run state and
prunes only with explicit confirmation (`--yes`/`--force`). Without it, `prune`
lists the candidates and changes nothing.

`prune` acts on two states and leaves completed and running runs alone:

- **Stale**: an unfinished run whose reservation has expired. `prune` removes the
  reservation and keeps the run directory. The run is then orphaned.
- **Orphaned**: an unfinished run with no reservation. `prune` **deletes the run
  directory**, including any finished cases.

Resume a run that you want to keep before you prune.

## Sidecars are operational, not canonical

`run.json`, `.reservation.json`, `.spoolctl.db`, `state.json`, and `job.json` are
operational state. **Reports and artifact replay do not require them** — scores
are recomputed from report artifacts, and `report_hash` stays based on the report
projection. `SOURCE_DATE_EPOCH` controls `created_ts` so manifest-parity tests are
deterministic. See [Artifact replay](/docs/replay/).
