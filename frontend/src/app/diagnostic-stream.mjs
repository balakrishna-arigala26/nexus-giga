/**
 * @param {Response} response
 * @param {(event: {status: string, message?: string, text?: string}) => void} onEvent
 */
export async function readDiagnosticStream(response, onEvent) {
  if (!response.ok) {
    if (response.status === 422) {
      throw new Error("Enter a fault description of 1 to 4,000 characters.");
    }
    throw new Error(`Diagnostics request failed (HTTP ${response.status}).`);
  }
  if (!response.body || response.headers.get("content-type")?.split(";")[0] !== "text/event-stream") {
    throw new Error("The server did not return a diagnostics stream.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) throw new Error("Connection to API lost before diagnostics completed.");

      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.split(/\r?\n\r?\n/);
      buffer = frames.pop() ?? "";
      for (const frame of frames) {
        const data = frame.split(/\r?\n/)
          .filter((line) => line.startsWith("data:"))
          .map((line) => line.slice(5).replace(/^ /, ""))
          .join("\n");
        if (!data) continue;

        const event = JSON.parse(data);
        if (event.status === "complete") return;
        if (event.status === "error") throw new Error(event.message || "Diagnostics failed.");
        onEvent(event);
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
