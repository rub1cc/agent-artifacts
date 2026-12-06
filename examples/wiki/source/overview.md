# Overview

| Field | Value |
|---|---|
| Owner | Platform team |
| Status | {draft} |
| Updated | 2026-12-06 |

How Fieldnote is built, how its API works, what's still open, and what shipped when. Start here, then follow the links.

> **Sample content.** Fieldnote is a made-up product; this wiki shows what the wiki type looks like.

## Pages

| Page | What it holds |
|---|---|
| [Architecture](architecture.md) | Clients, relay, storage and how a note syncs |
| [API](api.md) | Endpoints, auth and error codes |
| [Open items](open-items.md) | Questions, risks and gaps, with status |
| [Releases](releases.md) | What shipped, by version |

## Principles

| ID | Principle | Why |
|---|---|---|
| P1 | Offline first | People write on planes and in basements |
| P2 | Nothing is lost | A merged note beats a "newer" note |
| P3 | Boring server | The relay moves bytes; logic lives in clients |
| P4 | One schema everywhere | iOS, Android and web share the same note format |

## Glossary

- **Note**: a Yjs document with a title, body and tags.
- **Relay**: the server that forwards updates between a user's devices. See [Architecture](architecture.md#relay).
- **Snapshot**: a compacted copy of a note, stored nightly.
