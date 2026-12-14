---
title: FindingExcellence PRO Wiki
topics: [architecture]
---

# FindingExcellence PRO Wiki

This wiki documents the durable knowledge of FindingExcellence PRO: a privacy-first desktop application (Python 3.12+) that combines fast file search with local AI-powered analysis. All AI processing happens locally via Ollama—zero external API calls. The [Architecture hub](architecture) explains how the pieces relate; this page is the entry point.

## Wiki Structure

| Category | Purpose |
|----------|---------|
| [Architecture](architecture) | System boundaries, flows, and constraints |
| [Decisions](decisions/local-first) | Architectural choices and rationale |
| [Guides](guides/setup) | Operational task instructions |
| [Reference](reference/api-endpoints) | Exact contracts and configurations |

## Quick Navigation

- New to the codebase? Start with [Backend Server](architecture/backend)
- Working on the desktop UI? See [Frontend Desktop](architecture/frontend)
- Working on the file organizer? See [File Organizer](architecture/file-organizer)
- Need to run the app? See [Setup Guide](guides/setup)
- Working with AI features? See [AI Integration](architecture/ai-integration)
- Working on search? See [Search Subsystem](architecture/search)
- Building API changes? See [Backend Architecture](architecture/backend) and [API Reference](reference/api-endpoints)
- Why is this local-first? See [Local-First Privacy](decisions/local-first)
