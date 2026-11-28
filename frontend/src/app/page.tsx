"use client";

import { useState, useRef } from "react";
import ReactMarkdown from "react-markdown";

const conveyorDemo = "The M-204 conveyor motor is showing a high-temperature warning (WARN-M204-TEMP). What should maintenance check first?";

export default function Home() {
  const [query, setQuery] = useState("");
  const [statusMessages, setStatusMessages] = useState<string[]>([]);
  const [markdownOutput, setMarkdownOutput] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  
  // Refs to manage the connection and block ghost errors
  const eventSourceRef = useRef<EventSource | null>(null);
  const hasCompletedRef = useRef<boolean>(false);

  const runDiagnostics = () => {
    if (!query.trim() || isRunning) return;

    // 1. Reset the UI State and our success flag
    setMarkdownOutput("");
    setStatusMessages(["Connecting to A2A Orchestrator..."]);
    setIsRunning(true);
    hasCompletedRef.current = false;

    // 2. Safely close any hanging connections
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    // 3. Initialize the Server-Sent Events (SSE) Stream
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5000";
    const endpoint = new URL("/api/diagnose", apiUrl);
    endpoint.searchParams.set("query", query.trim());
    const eventSource = new EventSource(endpoint);
    eventSourceRef.current = eventSource;

    // ✨ The Typewriter Buffer Queue
    let textQueue = "";
    let isTyping = false;

    // ✨ The Typewriter function that pulls chunks from the queue
    const typeText = () => {
      if (textQueue.length > 0) {
        isTyping = true;
        // Peel off 3 characters at a time for smooth streaming
        const chunkToType = textQueue.substring(0, 3);
        textQueue = textQueue.substring(3);
        
        setMarkdownOutput((prev) => prev + chunkToType);
        
        // Loop the typing using the browser's native refresh rate
        requestAnimationFrame(typeText);
      } else {
        isTyping = false;
        if (hasCompletedRef.current) setIsRunning(false);
      }
    };

    // 4. Listen to the stream in real-time
    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);

        if (data.status === "connected") {
          setStatusMessages((prev) => [...prev, `[✓] ${data.message}`, "Routing to Diagnostics Agent..."]);
        } 
        else if (data.status === "processing") {
          setStatusMessages((prev) => [...prev, `> ${data.message}`]);
        } 
        else if (data.status === "chunk") {
          // Push new text to the queue instead of setting state directly
          textQueue += data.text;
          
          if (!isTyping) {
            typeText();
          }
        }
        else if (data.status === "complete") {
          hasCompletedRef.current = true; 
          setStatusMessages((prev) => [...prev, "[✓] Diagnostics complete. Terminating connection."]);
          
          eventSource.close();
          if (!isTyping) setIsRunning(false);
        } 
        else if (data.status === "error") {
          setStatusMessages((prev) => [...prev, `[ERROR] ${data.message}`]);
          eventSource.close();
          setIsRunning(false);
        }
      } catch {
        // Fallback in case raw markdown drops
        textQueue += event.data.replace(/^---\s*\n*/, "");
        if (!isTyping) typeText();
      }
    };

    eventSource.onerror = (err) => {
      if (hasCompletedRef.current) {
        return; 
      }

      console.error("EventSource failed:", err);
      setStatusMessages((prev) => [...prev, "[ERROR] Connection to API lost."]);
      eventSource.close();
      setIsRunning(false);
    };
  };

  return (
    <main className="min-h-screen bg-slate-900 text-slate-300 p-8 font-sans">
      <div className="max-w-4xl mx-auto">
        
        {/* Header */}
        <header className="mb-8 border-b border-slate-700 pb-4">
          <h1 className="text-3xl font-bold text-blue-400">
            Nexus-Giga <span className="text-slate-500 font-light">| A2A Diagnostic Console</span>
          </h1>
          <p className="text-slate-400 mt-2">Enterprise Multi-Agent Orchestrator</p>
        </header>

        {/* Input Section */}
        <div className="bg-slate-800 rounded-lg p-6 shadow-xl border border-slate-700 mb-6">
          <label htmlFor="query" className="block text-sm font-medium text-slate-400 mb-2">
            Issue Description / Telemetry Data
          </label>
          <div className="flex gap-4">
            <input
              type="text"
              id="query"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g., The V-101 Vacuum Gripper on Line 4 stopped working."
              className="flex-1 bg-slate-900 border border-slate-600 rounded-md px-4 py-2 text-slate-200 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 placeholder-slate-500"
              disabled={isRunning}
            />
            <button
              onClick={runDiagnostics}
              disabled={isRunning}
              className={`px-6 py-2 rounded-md font-medium transition-colors flex items-center gap-2 ${
                isRunning 
                  ? "bg-blue-800 text-slate-400 cursor-not-allowed" 
                  : "bg-blue-600 hover:bg-blue-700 text-white"
              }`}
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M11.3 1.046A1 1 0 0112 2v5h4a1 1 0 01.82 1.573l-7 10A1 1 0 018 18v-5H4a1 1 0 01-.82-1.573l7-10a1 1 0 011.12-.38z" clipRule="evenodd" />
              </svg>
              {isRunning ? "Diagnosing..." : "Run Diagnostics"}
            </button>
          </div>
          <button
            type="button"
            onClick={() => setQuery(conveyorDemo)}
            disabled={isRunning}
            className="mt-3 text-sm text-blue-300 underline hover:text-blue-200 disabled:opacity-50"
          >
            Load M-204 demo
          </button>
        </div>

        {/* Terminal / Output Section */}
        <div className="bg-black rounded-lg shadow-2xl border border-slate-700 overflow-hidden min-h-[400px] flex flex-col">
          
          {/* Terminal Header */}
          <div className="bg-slate-800 px-4 py-2 border-b border-slate-700 flex gap-2">
            <div className="w-3 h-3 rounded-full bg-red-500"></div>
            <div className="w-3 h-3 rounded-full bg-yellow-500"></div>
            <div className="w-3 h-3 rounded-full bg-green-500"></div>
          </div>

          {/* Terminal Body */}
          <div className="p-6 flex-1 overflow-y-auto">
            {/* Real-time Status Stream */}
            <div className="text-sm font-mono text-emerald-400 mb-4">
              {statusMessages.length === 0 ? "Ready for input..." : statusMessages.map((msg, idx) => (
                <div key={idx}>{msg}</div>
              ))}
              {isRunning && <span className="animate-pulse">_</span>}
            </div>

            {/* Rendered Markdown Output */}
            {markdownOutput && (
              <div className="markdown-body text-slate-300 font-sans mt-6 pt-6 border-t border-slate-800">
                <ReactMarkdown>{markdownOutput}</ReactMarkdown>
              </div>
            )}
          </div>
        </div>

      </div>
    </main>
  );
}
