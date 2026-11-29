# Nexus-Giga handoff

PR #1 merged into `main` at `48bcac4`. It includes the V-101 and M-204 diagnostics demos backed by SQLite, Pinecone, and Mem0, plus regression tests and GitHub Actions workflows. [Merged pull request](https://github.com/balakrishna-arigala26/nexus-giga/pull/1)

## Verification

The latest local verification ran from clean `main` at `6a82331`. Both regression suites passed, and both reports streamed to completion in the browser.

| Demo | Offline regression | Live regression | Browser smoke test |
| --- | --- | --- | --- |
| V-101 | Passed | Passed | Stream completed and cited page 1 of the Vacuum Gripper Manual and maintenance tickets #882 and #904. |
| M-204 | Passed | Passed | Stream completed and cited page 1 of the Conveyor Motor Manual and maintenance tickets #1204 and #1217. |

The regression suites check that V-101's current root cause remains unconfirmed and that M-204 checks airflow first as directed by the manual. The frontend and backend were stopped after the smoke tests, and the working tree was verified clean.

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

# Live
NEXUS_DEMO_TEST_API_URL=http://127.0.0.1:5001 uv run --locked --python 3.12 \
  -m unittest -v backend.tests.test_demo_reports.LiveDemoReportTests
```
