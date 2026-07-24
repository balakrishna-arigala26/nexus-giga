# Use the official lightweight Python 3.12 image
FROM python:3.12-slim

# Cpoy the pre-compiled `uv` binary directly from Astral's official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Force Python to not buffer output (critical for streaming logs & SSE)
ENV PYTHOUNNBUFFERED=1

# Set the working directory inisde the container
WORKDIR /app

# Copy the dependency files first to leverage Docker layer caching
COPY pyproject.toml uv.lock ./

# Install dependencies using uv (create the .venv automatically)
RUN uv sync --frozen --no-dev --no-cache

# Copy the rest of the application code
COPY backend/ ./backend/
COPY data/ ./data/
COPY start_backend.sh ./

# Command to execute our startup script
CMD ["./start_backend.sh"]
