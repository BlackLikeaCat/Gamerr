# Architecture

## Modules

1. Scanner
2. DAT parser and matcher
3. Database models and migrations
4. Metadata providers
5. Duplicate and region detection
6. Download queue and indexers
7. Web dashboard

## Plugin Direction

- Metadata providers implement a shared backend interface.
- DAT importers remain isolated by source format.
- Download clients and indexers follow adapter contracts.
- Console-specific parsing rules remain registry-driven.
