# 🏭 Nexus-Giga

## Enterprise Multi-Agent Supply Chain & Maintenance Orchestrator

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/Protocol-MCP-purple.svg)](https://modelcontextprotocol.io/)
[![Vector DB](https://img.shields.io/badge/Database-Pinecone-blue.svg)](https://www.pinecone.io/)
[![OpenAI](https://img.shields.io/badge/AI-OpenAI-412991.svg)](https://openai.com/)
[![Anthropic](https://img.shields.io/badge/AI-Anthropic_Claude-D97757.svg)](https://www.anthropic.com/)
[![Gemini](https://img.shields.io/badge/AI-Google_Gemini-8E75B2.svg)](https://gemini.google.com/)
[![React](https://img.shields.io/badge/UI-Next.js-black.svg)](https://nextjs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Docker](https://img.shields.io/badge/Container-Docker-2496ED.svg)](https://www.docker.com/)

### 📖 Overview

Nexus-Giga is an autonomous, multi-agent ecosystem designed for industrial giga-factories. It bridges the critical gap between unstructured technical knowledge (PDF equipment manuals) and structured enterprise data (telemetry, SQL databases) to fully automate the equipment maintenance and procurement lifecycle.

By leveraging Agentic RAG, Enterprise Long-Term Memory (Mem0), and the Model Context Protocol (MCP), Nexus-Giga ensures secure, localized data processing while granting cloud agents the context they need to perform autonomous factory triage.

To handle the constraints of private enterprise packages, Nexus-Giga utilizes a hybrid deployment architecture: a hyper-optimized, multi-stage Dockerized Next.js frontend (reduced from 1.6GB to 187MB for rapid cloud scaling) securely communicating with a native Python FastAPI orchestrator managed entirely by Astral's `uv`.

![Nexus-Giga Hybrid Architecture](assets/images/nexus-giga-architecture.png)

*Fig: Nexus-Giga Enterprise Hybrid Architecture detailing the multi-agent orchestrator, FastMCP data bridge, and Dockerized Next.js console.*

### 💡 Key Engineering Challenges Solved

- **Python Memory Truncation:** Complex multi-agent memory states were being truncated by Python's standard `repr()` limits before streaming. Engineered a recursive deep-string extraction algorithm in FastAPI to hunt down and yield raw Markdown tokens.

- **The SSE Race Condition:** Solved an ungraceful socket closure bug between FastAPI and the native Web Fetch API by implementing a dual-shield connection manager (utilizing `is_disconnected()` in Python and explicit state Refs in React) to guarantee safe TCP handshakes.

- **Asynchronous UX Smoothing:** Because Google ADK accumulates reasoning tokens before emitting large 1500+ character blocks, implemented a client-side buffering queue using `requestAnimationFrame` to artificially reconstruct a flawless, word-by-word typewriter effect.

### 📊 Project Roadmap & Status

- **[x] Phase 1: The Secure Data Bridge** (Complete)

- **[x] Phase 2: Enterprise Knowledge & Memory** (Complete)

- **[x] Phase 3: The Multi-Agent Brain** (Complete)

- **[x] Phase 4: Streaming & UX** (Complete)

- **[x] Phase 5: Evaluation & Observability** (Complete)

- **[x] Phase 6: Hybrid Containerization & Production** (Complete)

- **[ ] Phase 7: GCP Cloud Deployment (Up Next)**

### 🏗️ Architecture & Tech Stack

#### Phase 1 to 5: Core Brain & Data

- **Vector Database:** Pinecone (Configured for Hybrid Search: Dense + Sparse vectors)

- **Protocol:** FastMCP (Strict read-only SQLite connections to prevent DB hallucinations)

- **RAG & Memory:** LlamaIndex & Mem0

- **Orchestration & Reasoning:** Google ADK running Anthropic Claude Sonnet 4.6

- **API Bridge:** FastAPI (Port 5000) utilizing Server-Sent Events (SSE) with custom **Deep Artifact Parsing** to bypass Python repr() truncation limits.

- **Frontend UX:** Next.js application utilizing a custom `requestAnimationFrame` text-queue to guarantee buttery-smooth, deterministic Markdown typing effects regardless of backend chunking behavior.

- **Observability:** Automated LLM-as-a-judge evaluation via Ragas and real-time telemetry via LangSmith.

#### Phase 6: Enterprise Hybrid Architecture

To securely handle private enterprise packages (`a2a`, `google-adk`) while maintaining a cloud-ready UI, the system utilizes a hybrid local/containerized architecture:

- **The Backend (Native via** `uv`): The Python orchestrator and API bridge run natively to bypass Docker registry restrictions on private SDKs. Dependency management is handled blazingly fast via Astral's `uv`.

- **The Frontend (Docker):** The Next.js React console is containerized using a multi-stage Docker build, utilizing Next.js `standalone` mode to shrink the production image from 1.6GB down to ~187MB.

### 📂 Repository Structure

```text
📦 nexus-giga
├── 📂 assets                 # Static assets for documentation
│   └── 🖼️ images             # Execution screenshots and architecture diagrams
├── ⚙️ backend                # Core Python application logic
│   ├── 🌐 api                # Multi-agent orchestrator & API bridging
│   │   ├── 🐍 a2a_server.py  # Deterministic Google ADK Agent Server
│   │   └── 🐍 main.py        # FastAPI SSE Streaming Bridge
│   ├── 🔌 mcp                # Secure data integration layer
│   │   └── 🐍 mcp_server.py  # FastMCP bridge connecting LLMs to local DB
│   ├── 🧠 memory             # Stateful agent memory
│   │   └── 🐍 memory_manager.py
│   ├── 📚 rag                # Knowledge retrieval pipeline
│   │   └── 🐍 ingest.py      # Vectorization and database ingestion
│   └── 🧪 tests              # System validation & testing
│       ├── 🐍 evaluate_system.py
│       └── 🐍 test_a2a_client.py
├── 🗄️ data                   # Local databases and raw files
│   ├── 🗃️ factory_inventory.db
│   └── 📄 V-101_Vacuum_Gripper_Manual.pdf
├── 💻 frontend               # Next.js React Enterprise Console
│   ├── 🐳 Dockerfile         # Multi-stage optimized UI build
│   ├── 🌍 public             # Public static assets (SVGs, icons)
│   ├── ⚛️ src/app            # Next.js App Router components
│   │   ├── 🎨 globals.css
│   │   ├── 🧩 layout.tsx
│   │   └── 📄 page.tsx
│   └── 🛠️ configs            # UI settings (package.json, next.config.ts, etc.)
├── 📜 scripts                # Database and data bootstrapping utilities
│   ├── 🐍 generate_pdf.py    # Creates mock technical manuals
│   └── 🐍 init_db.py         # Seeds the SQLite database
├── 🐳 docker-compose.yml     # Container orchestration for the UI
├── 📦 pyproject.toml         # Python dependency configurations (uv)
├── 🔒 uv.lock                # Locked Python dependency resolution
├── 📖 README.md              # Main project documentation
└── ⚖️ LICENSE                # Open-source license terms
```

### 🚀 Run the diagnostic demos locally

Install Python 3.12 through `uv`, and have Node.js 20.9 or newer, npm, and curl available.

1. In the repository root, set `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, and `PINECONE_API_KEY` in `.env`. Use a Pinecone dense index with 1,536 dimensions and the `dotproduct` metric. The default index is `nexus-giga-hybrid`. Set `PINECONE_INDEX` to use a different index.
2. Run the data setup once from the repository root. The SQLite seed fills missing demo rows, the PDF ingestion upserts stable page IDs into the `nexus-giga-manuals` namespace, and the Mem0 seed adds missing tickets to a persistent store in `data/maintenance_memory/`. Set `PINECONE_NAMESPACE` to select a different manual namespace. If you run the demo immediately after indexing, allow a short delay for Pinecone queries to see the pages.

   ```bash
   uv sync --locked --python 3.12
   uv run -m scripts.init_db
   uv run -m backend.rag.ingest
   uv run -m backend.memory.memory_manager
   ```

3. Run `./start_backend.sh`. The script starts the A2A agent on `127.0.0.1:8001`, waits for its agent card, and starts FastAPI on `127.0.0.1:5000`.
4. In a second terminal, run `cd frontend`, `npm ci`, and `npm run dev`. Open [the local console](http://localhost:3000).
5. Enter `The V-101 Vacuum Gripper on Line 4 stopped working and is flashing ERR-V101-01. Can you diagnose this?` and click **Run Diagnostics**. The report should show the SQLite record alongside the reported fault, cite the PDF page retrieved from Pinecone, and reference the matching Mem0 ticket.

To try the conveyor motor scenario, click **Load M-204 demo**, then **Run Diagnostics**. The report should show the SQLite high-temperature warning, cite page 1 of the M-204 manual, and reference relevant M-204 tickets such as #1204. The manual and tickets are sample data. If you set up the V-101 demo earlier, rerun the Pinecone and Mem0 setup commands above to index the M-204 manual, tag the existing V-101 pages with their equipment ID, and add the new tickets.

Name additional manuals `<equipment-id>_<name>.pdf` so Pinecone can filter the indexed pages by equipment ID.

You can run the frontend in Docker with `docker compose up --build frontend` while the backend runs on the host. Set `NEXT_PUBLIC_API_URL` before building the frontend to target a different API URL. If you use a different frontend origin, set `NEXUS_FRONTEND_ORIGINS` before starting the backend. For example, use `NEXUS_FRONTEND_ORIGINS=http://localhost:3001 ./start_backend.sh` with `npm run dev -- --port 3001`.

If port 5000 is occupied, start the backend with `PORT=5001 ./start_backend.sh` and set `NEXT_PUBLIC_API_URL=http://localhost:5001` when starting or building the frontend.

### Run private staging with sample data

The [private staging guide](staging/README.md) covers the local production build, authenticated HTTPS, and automated restart and concurrency checks.

### Run the demo regression tests

The console sends `POST /api/diagnose` with a JSON body such as `{"query":"V-101 stopped working"}`. Use a description of 1 to 4,000 characters. The response is a Server-Sent Events stream with JSON `data` frames and a terminal `complete` or `error` event. API clients using the former GET route need to switch to POST.

With the demo data seeded and the backend running, test both reports through the same streaming API the console uses. Set the URL to your backend port. This makes two live diagnostics requests using the configured providers.

```bash
NEXUS_DEMO_TEST_API_URL=http://127.0.0.1:5000 uv run -m unittest -v backend.tests.test_demo_reports
```

Run the same command without `NEXUS_DEMO_TEST_API_URL` to check that the assertions reject sample regressions without making provider calls.

On GitHub, **Demo regression checks** runs the offline report assertions, diagnostic endpoint tests, and browser stream-reader tests on every pull request. To run the live suite, add `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, and `PINECONE_API_KEY` as repository Actions secrets. Once the workflow is on the default branch, open **Actions → Live demo regression checks → Run workflow** and select a trusted branch. The workflow seeds the sample manuals in `nexus-giga-ci` and uses the repository variable `PINECONE_INDEX` if set, or `nexus-giga-hybrid` by default.

### 🛡️ Security & Privacy

This application is designed with enterprise zero-trust principles. The MCP server acts as an isolation layer. Language models are only provided explicitly defined tools (e.g., `get_equipment_status`) and cannot execute arbitrary SQL queries against the local datastore. Private dependencies (`a2a`, `google-adk`) are protected via native host execution.

### 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.
