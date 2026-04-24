# Stage 1: Python build
FROM python:3.10-slim as python-stage

WORKDIR /app

# Install Python dependencies
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Install the package
COPY src/python/ /app/src/python/
RUN pip install --no-cache-dir -e /app/src/python

# Stage 2: Node.js build
FROM node:20-alpine as node-stage

WORKDIR /app

# Install Node.js dependencies
COPY src/ts/package*.json /app/src/ts/
RUN cd /app/src/ts && npm install

# Build TypeScript
COPY src/ts/ /app/src/ts/
RUN cd /app/src/ts && npm run build

# Stage 3: Final runtime image
FROM python:3.10-slim

WORKDIR /app

# Install runtime dependencies (Python + Node.js)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python packages from python-stage
COPY --from=python-stage /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY --from=python-stage /usr/local/bin /usr/local/bin

# Copy Node.js from node-stage
COPY --from=node-stage /app/src/ts/node_modules /app/src/ts/node_modules
COPY --from=node-stage /app/src/ts/dist /app/src/ts/dist
COPY --from=node-stage /app/src/ts/package*.json /app/src/ts/

# Set up entrypoint
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["--help"]