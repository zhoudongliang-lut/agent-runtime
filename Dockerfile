FROM python:3.13-slim

WORKDIR /app

# Install Node.js for frontend build
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm && rm -rf /var/lib/apt/lists/*

# Install Python deps
COPY pyproject.toml .
RUN pip install --no-cache-dir .

# Build frontend
COPY web-ui/ web-ui/
RUN cd web-ui && npm ci && npm run build

# Copy source
COPY src/ src/
COPY skills/ skills/

# Runtime
ENV AGENT_HOST=0.0.0.0
ENV AGENT_PORT=8420
EXPOSE 8420

CMD ["python", "-m", "agent_runtime"]
