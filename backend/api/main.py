import asyncio
import json
import logging
import os

import httpx
from a2a.client import ClientConfig, ClientFactory
from a2a.client.helpers import create_text_message_object
from a2a.types import Message, TaskArtifactUpdateEvent, TaskState, TextPart
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)
app = FastAPI(title="Nexus-Giga Streaming API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "NEXUS_FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", include_in_schema=False)
def redirect_to_docs():
    return RedirectResponse(url="/docs")


def sse(status: str, **data: str) -> str:
    return f"data: {json.dumps({'status': status, **data})}\n\n"


async def a2a_stream_generator(query: str, request: Request):
    """Stream the agent's report and surface failed or empty diagnoses."""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=5.0)) as http:
            client = await ClientFactory.connect(
                "http://127.0.0.1:8001", ClientConfig(httpx_client=http)
            )
            yield sse("connected", message="Connected to A2A Orchestrator...")
            yield sse("processing", message="Agent is diagnosing the issue...")

            report_started = False
            message = create_text_message_object(content=query)
            async for event in client.send_message(message):
                if await request.is_disconnected():
                    return

                if isinstance(event, Message):
                    parts = event.parts
                else:
                    task, update = event
                    if task.status.state in {TaskState.failed, TaskState.canceled, TaskState.rejected}:
                        raise RuntimeError(f"Diagnostics task ended in state {task.status.state.value}")
                    if isinstance(update, TaskArtifactUpdateEvent):
                        parts = update.artifact.parts
                    elif update is None and task.status.state == TaskState.completed and not report_started:
                        parts = [part for artifact in (task.artifacts or []) for part in artifact.parts]
                    else:
                        continue

                for part in parts:
                    if isinstance(part.root, TextPart) and part.root.text.strip():
                        report_started = True
                        # ADK can deliver the whole report in one artifact. Send it in lines
                        # so the browser can render progress as it receives the report.
                        for line in part.root.text.splitlines(keepends=True):
                            yield sse("chunk", text=line)
                            await asyncio.sleep(0.01)

            if not report_started:
                raise RuntimeError("Diagnostics agent returned no report")
            yield sse("complete", message="Done")
    except Exception:
        logger.exception("Diagnostics request failed")
        yield sse("error", message="Diagnostics failed. Check the backend logs for details.")


class DiagnosticRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)

    @field_validator("query")
    @classmethod
    def strip_query(cls, query: str) -> str:
        if not (query := query.strip()):
            raise ValueError("Enter a fault description")
        return query


@app.post("/api/diagnose", response_class=StreamingResponse)
async def diagnose_endpoint(request: Request, diagnosis: DiagnosticRequest):
    return StreamingResponse(
        a2a_stream_generator(diagnosis.query, request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=os.getenv("NEXUS_API_HOST", "0.0.0.0"), port=int(os.getenv("PORT", 5000)))
