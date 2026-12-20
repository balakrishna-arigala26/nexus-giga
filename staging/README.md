# Private staging with sample data

This Linux setup runs the production frontend build and diagnostic API behind an authenticated HTTPS proxy on `127.0.0.1:8443`. The frontend, API, and agent also bind to loopback. Keep the machine itself restricted to trusted users. Use seeded samples while company sign-in and equipment permissions are pending.

## Prepare and verify

From the checkout root, run the commands below. The setup uses `uv`, Python 3.12, Node.js and npm, OpenSSL, `curl`, and the Linux utilities `flock` and `setsid`. Configure the demo provider keys and Pinecone index as described in the root README. Allow the test to make live model and retrieval calls. Ports 3001, 5001, 8001, and 8443 must be free.

```bash
bash staging/staging.sh prepare
bash staging/staging.sh verify
```

`prepare` installs the locked dependencies, builds the frontend, and seeds a dedicated SQLite database, Mem0 store, and Pinecone namespace. `verify` starts staging, checks that anonymous requests are denied, and runs both reports through TLS with certificate verification enabled. It restarts the stack without reseeding, compares the SQLite and Mem0 records, and checks that both reports complete during each of three overlapping request pairs. It stops its processes on exit. Pass a number to set the pair count, for example `bash staging/staging.sh verify 1`.

## Start, restart, and roll back

```bash
bash staging/staging.sh serve
```

The default state directory is `.env.private-staging/package`, and you can override it with `NEXUS_STAGING_DIR`. It contains the sample data, namespace, logs, local certificate, and generated password for the `staging` user. For an API client, trust the `cert.pem` file explicitly and supply the saved staging password. For browser access, configure trust for that certificate using the browser or OS trust store. The certificate covers loopback and has a 90-day validity period.

To restart, stop `serve` with Ctrl-C and run it again using the same state directory. To roll back a code update, stop staging, check out the last verified revision in a clean checkout, point `NEXUS_STAGING_DIR` at the saved state, and rebuild with `prepare` before starting. Keep the sample data and credentials outside any public web root. An approved remote deployment still needs an operator-managed HTTPS entry point and service supervision.
