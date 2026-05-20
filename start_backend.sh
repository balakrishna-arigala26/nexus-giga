#!/bin/bash

# Start the Google ADK Agent Server in the background
echo "Starting A2A Server..."
uv run python backend/api/a2a_server.py &

# Start the FastAPI SSE Bridge in the foreground
echo "Starting FastAPI Bridge..."
uv run python backend/api/main.py