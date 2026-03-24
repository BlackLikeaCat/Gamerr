# Gamerr

Gamerr is a self-hosted ROM cataloging and management application inspired by the Radarr/Sonarr ecosystem. It scans local ROM libraries, matches files against canonical DAT data, enriches metadata from external providers, and exposes a web UI for library management.

## Stack

- Backend: FastAPI, SQLAlchemy, SQLite/PostgreSQL
- Frontend: React + TypeScript + Vite
- Config: `config.yaml`
- Deployment: Docker Compose

## Current Status

Implemented:

- Project scaffold
- Shared backend foundations
- Library scanner module
- Scanner API route
- Scanner unit tests

Planned next:

- DAT parser and ingestion pipeline
- Persistent database models
- Metadata provider abstraction
- Duplicate and region detection
- Download queue
- Frontend application shell

