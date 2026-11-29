import assert from "node:assert/strict";
import test from "node:test";
import { readDiagnosticStream } from "../src/app/diagnostic-stream.mjs";

function streamResponse(...chunks) {
  return new Response(new ReadableStream({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(typeof chunk === "string" ? new TextEncoder().encode(chunk) : chunk);
      }
      controller.close();
    },
  }), { headers: { "content-type": "text/event-stream; charset=utf-8" } });
}

test("reads split events and UTF-8 characters, plus multiple events in one chunk", async () => {
  const first = new TextEncoder().encode('data: {"status":"chunk","text":"🔧 Report"}\r\n\r\n');
  const split = first.indexOf(0xf0) + 1;
  const response = streamResponse(
    'data: {"status":"processing"}\n\n',
    first.slice(0, split),
    first.slice(split, -1),
    first.slice(-1),
    'data: {"status":"chunk","text":"!"}\n\ndata: {"status":"complete"}\n\n',
  );
  const events = [];

  await readDiagnosticStream(response, (event) => events.push(event));

  assert.deepEqual(events, [
    { status: "processing" },
    { status: "chunk", text: "🔧 Report" },
    { status: "chunk", text: "!" },
  ]);
  assert.equal(response.body.locked, false);
});

test("surfaces a server error and releases the stream", async () => {
  const response = streamResponse('data: {"status":"error","message":"Provider unavailable"}\n\n');
  await assert.rejects(readDiagnosticStream(response, assert.fail), /Provider unavailable/);
  assert.equal(response.body.locked, false);
});

test("rejects a stream that disconnects before completion", async () => {
  const response = streamResponse('data: {"status":"chunk","text":"partial report"}\n\n');
  await assert.rejects(readDiagnosticStream(response, () => {}), /before diagnostics completed/);
  assert.equal(response.body.locked, false);
});

test("surfaces HTTP validation errors before reading a stream", async () => {
  const response = new Response(null, { status: 422 });
  await assert.rejects(readDiagnosticStream(response, assert.fail), /1 to 4,000 characters/);
});
