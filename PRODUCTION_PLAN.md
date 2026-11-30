# Nexus-Giga production plan

## Pilot goal

Run Nexus-Giga as a read-only maintenance assistant for one asset family and one recurring fault workflow on a single production line. Start in shadow mode. Technicians follow their existing procedures, then compare the report's evidence and first recommended check with their own assessment. A maintenance lead owns the case review and the decision to expand.

The current demo streams reports for V-101 and M-204 using seeded SQLite, Pinecone, and Mem0 records. Both cases have offline, live, and browser verification. The production pilot adds approved plant data, controlled access, verifiable evidence, and a supported staging deployment. [Demo baseline and verification](HANDOFF.md)

## Prioritized backlog

| Order | Work | Deliverable |
| --- | --- | --- |
| 1 | Select the pilot workflow and agree on data use | Name the maintenance lead, line, asset family, recurring fault, and source owners. Identify the approved maintenance export, applicable manual revisions, and historical cases. Agree on which fields can be sent to model and embedding providers and what can be retained. |
| 2 | Harden the diagnostic request path | **Complete.** Fault descriptions now travel in the body of `POST /api/diagnose`. Both demos still stream to completion. [Merged PR #6](https://github.com/balakrishna-arigala26/nexus-giga/pull/6) |
| 3 | Control access before connecting plant records | Add company sign-in and enforce site and equipment authorization in the API and retrieval tools. Keep the agent endpoint private. Give the service read-only access to pilot data and separate staging credentials. |
| 4 | Connect one approved data source per evidence type | Import equipment status and maintenance history from an approved read-only export. Index the applicable manuals. Carry equipment IDs, source record IDs, timestamps, document revisions, and page numbers through retrieval and into the report. Make missing, stale, and conflicting evidence visible. |
| 5 | Validate reports against retrieved evidence and technician judgments | Check citations against the evidence returned for the requested asset. Build a reviewed case set covering the normal workflow, stale data, source disagreement, a wrong manual revision, a source outage, and an unconfirmed cause. Keep V-101 and M-204 as regression cases. |
| 6 | Deploy to authenticated staging and run the shadow pilot | Add persistent storage, readiness checks, structured request logs, and a rollback procedure. Test concurrent streams, restarts, and provider failures. Measure stream completion, time to first output, total latency, error rate, and cost per report. Run the shadow pilot and review disagreements with the maintenance lead. |

Use a single backend instance for the pilot if it meets the agreed load and recovery targets. Move local SQLite and embedded Mem0 state to shared storage or approved upstream services before adding backend replicas. Work orders, parts ordering, and machine controls belong to a later phase with separate permissions and explicit human approval. [Agent permissions and approval guidance](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)

## Read-only pilot acceptance criteria

- [ ] **Scope and access.** An approved technician can run a diagnosis for an in-scope asset. An unauthenticated user and a user without access to that asset are denied before retrieval. The agent's service accounts have no permission to modify plant records or equipment.
- [ ] **Traceable data.** A reviewer can trace every citation in the acceptance cases to the retrieved record for that equipment. Reports show the status source and timestamp, the applicable manual revision and page, and the ticket IDs used. Reports distinguish the operator's observations from stored status.
- [ ] **Appropriate uncertainty.** Cases with missing, stale, or conflicting evidence surface the limitation. The report leaves the cause unconfirmed when current evidence cannot establish it. A provider failure gives the operator a clear error or marks the affected source unavailable.
- [ ] **End-to-end reliability.** In authenticated staging, both seeded demos and the agreed pilot cases stream to completion under the agreed pilot load. Evidence behind the seeded demos stays intact. A restart preserves staged data, and a failed or interrupted stream leaves the console ready to retry.
- [ ] **Privacy and support.** Verify that fault descriptions stay out of request URLs and that credentials and raw incident text stay out of routine logs. A designated owner can trace a failed request by ID and carry out the documented recovery procedure.
- [ ] **Technician sign-off.** Before shadow mode, agree on the case set, review period, and targets for citation accuracy, first-check agreement, stream completion, latency, and cost. Compare reports with normal triage, review each material disagreement, and record results against the agreed targets. Expand only after the maintenance lead accepts the results.

## Completed POST migration

PR #6 merged into `main` at `aa0f3c3`. The Next.js console and live regression client send a JSON body to `POST /api/diagnose`. The API rejects blank and oversized descriptions before calling the agent. The console reads Server-Sent Events through streaming `fetch` and continues to render the report incrementally. [Merged PR #6](https://github.com/balakrishna-arigala26/nexus-giga/pull/6)

### Latest verification on `main` at `aa0f3c3`

The offline report assertions, POST endpoint contract tests, and browser stream-reader tests passed locally. The required offline job also passed on PR #6. [GitHub Actions job](https://github.com/balakrishna-arigala26/nexus-giga/actions/runs/46291825118/job/141436910489)

| Demo | Offline regression | Live regression over POST | Browser smoke test over POST |
| --- | --- | --- | --- |
| V-101 | Passed | Passed | Stream completed. Cited page 1 of the Vacuum Gripper Manual and tickets #882 and #904. The current root cause remained unconfirmed. |
| M-204 | Passed | Passed | Stream completed. Cited page 1 of the Conveyor Motor Manual and tickets #1204 and #1217. The report put airflow first as directed by the manual. |

The first V-101 browser attempt hit a 30-second diagnostic-tool timeout while the two demos overlapped. V-101 passed on a separate retry. Concurrent-stream reliability remains part of staging validation. The local frontend and backend were stopped after the smoke tests.
