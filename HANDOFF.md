# Nexus-Giga handoff

PR #1 merged into `main` at `48bcac4`. It includes the V-101 and M-204 diagnostics demos backed by SQLite, Pinecone, and Mem0, plus regression tests and GitHub Actions workflows. [Merged pull request](https://github.com/balakrishna-arigala26/nexus-giga/pull/1)

## Verification

The latest local verification ran from clean `main` at `712b367`. The offline report assertions, POST endpoint contract tests, and browser stream-reader tests passed. Both reports streamed to completion over `POST /api/diagnose` in the live regression suite and in the sequential browser smoke tests. The backend logged `200 OK` for all four requests. [Merged POST migration](https://github.com/balakrishna-arigala26/nexus-giga/pull/6)

| Demo | Offline regression | Live regression over POST | Browser smoke test over POST |
| --- | --- | --- | --- |
| V-101 | Passed | Passed | Cited page 1 of the Vacuum Gripper Manual and maintenance tickets #882 and #904. The current root cause remained unconfirmed. |
| M-204 | Passed | Passed | Cited page 1 of the Conveyor Motor Manual and maintenance tickets #1204 and #1217. The report put airflow first as directed by the manual. |

The frontend, backend, and diagnostics agent were stopped after the smoke tests, and the working tree was verified clean.

- The required offline job passed on the POST migration and production plan PRs. [PR #6 offline job](https://github.com/balakrishna-arigala26/nexus-giga/actions/runs/46291825118/job/141436910489) · [PR #7 offline job](https://github.com/balakrishna-arigala26/nexus-giga/actions/runs/46370457830/job/141685826257)
- Earlier GitHub Actions runs also passed. [Offline run](https://github.com/balakrishna-arigala26/nexus-giga/actions/runs/46168695230) · [Live run](https://github.com/balakrishna-arigala26/nexus-giga/actions/runs/46169532304)
- The offline check is required for PRs into `main`. The live workflow runs on manual dispatch. [Branch ruleset](https://github.com/balakrishna-arigala26/nexus-giga/rules/28335575) · [Live workflow](https://github.com/balakrishna-arigala26/nexus-giga/actions/workflows/demo-regressions-live.yml)

## Restart the app

From the repository root, start the backend:

```bash
PORT=5001 NEXUS_FRONTEND_ORIGINS=http://127.0.0.1:3001 ./start_backend.sh
```

In a second terminal, start the frontend and open the [local console](http://127.0.0.1:3001/):

```bash
cd /home/balu/nexus-giga/frontend
NEXT_PUBLIC_API_URL=http://127.0.0.1:5001 npm run dev -- --hostname 127.0.0.1 --port 3001
```

## Rerun the tests

Run these commands from the repository root. The live suite uses the running backend, seeded demo data, and the provider keys in `.env`. [Setup guide](README.md#-run-the-diagnostic-demos-locally)

```bash
# Offline
uv run --no-project --python 3.12 python -m unittest -v \
  backend.tests.test_demo_reports.DemoReportAssertionTests
uv run --locked --python 3.12 python -m unittest -v \
  backend.tests.test_diagnose_endpoint
node --test frontend/tests/diagnostic-stream.test.mjs

# Live
NEXUS_DEMO_TEST_API_URL=http://127.0.0.1:5001 uv run --locked --python 3.12 \
  -m unittest -v backend.tests.test_demo_reports.LiveDemoReportTests
```
