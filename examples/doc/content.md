# ADR-012: Offline sync with CRDTs

| Field | Value |
|---|---|
| Status | {accepted} |
| Owner | Sync team |
| Audience | Mobile, web and backend engineers |
| Updated | 2026-12-06 |

Fieldnote will sync notes with a CRDT (Yjs) on every client and a thin relay on the server, replacing last-write-wins. Edits made offline on two devices will merge instead of one silently overwriting the other.

> **Sample content.** Fieldnote is a made-up product; this page shows what the doc type looks like.

## Context

Today each note is one row; the client sends the whole body on save and the server keeps the newest write. That was fine for one device per person. Now 41% of weekly users edit on two or more devices, and support tickets about "lost edits" have tripled since March.

### What goes wrong

- Two devices edit the same note while one is offline.
- The later save wins, even if it was made from an older copy.
- The earlier edit is gone, with no conflict shown to the user.

### Constraints

- Works fully offline, including create and delete.
- No change visible to users other than edits no longer disappearing.
- Server cost may not grow more than 15%.

## Options

| Option | Merges offline edits | Effort | Server cost | Verdict |
|---|---|---|---:|---|
| Last-write-wins (today) | No | None | +0% | {conflict} |
| Conflict copies | Partly: the user merges by hand | Low | +2% | {deferred} |
| Operational transform | Only while connected | High | +40% | {blocked} |
| CRDT (Yjs) + relay | Yes | Medium | +9% | {accepted} |

Operational transform needs a central server to order operations, so it doesn't help offline. Conflict copies are honest but push the merge onto the user.

## Decision

Adopt **Yjs** documents per note. Clients keep the document and its update log in local storage; the server stores compacted snapshots and relays updates between a user's devices.

```mermaid
sequenceDiagram
  participant Phone
  participant Relay
  participant Laptop
  Phone->>Phone: edit offline, queue update B
  Laptop->>Relay: update A
  Phone->>Relay: reconnect, send queued update B
  Relay-->>Phone: update A
  Relay-->>Laptop: update B
  Note over Phone,Laptop: both apply A and B and end up the same
```

Applying an update is the same on every platform:

```ts
import * as Y from 'yjs'

export function applyRemote(doc: Y.Doc, update: Uint8Array) {
  Y.applyUpdate(doc, update, 'remote') // order doesn't matter: merges converge
}
```

## Consequences

- Edits from every device survive, merged character by character.
- Notes take about 1.6× the disk space until compaction, which runs nightly.
- Search indexing moves from "on save" to "on snapshot".
- Old clients keep working through a compatibility endpoint for two releases.

## Risks

| ID | Risk | Mitigation | Status |
|---|---|---|---|
| R-1 | Large notes (over 5 MB) load slowly | Lazy-load history; snapshot on open | {open} |
| R-2 | Migration corrupts a note | Dry run on a copy; keep the old row 30 days | {resolved} |
| R-3 | Relay outage blocks sync | Clients keep queueing; nothing is lost | {accepted} |

## Rollout

1. Ship the Yjs client behind a flag to internal users.
2. Migrate 5% of accounts; watch "lost edit" tickets and sync errors.
3. Migrate everyone; remove last-write-wins after two releases.

---

Sample document made with the doc type. Edit `content.md`, then run `agent-artifacts build examples/doc`.
