# Architecture

| Field | Value |
|---|---|
| Owner | Sync team |
| Status | {accepted} |

Three parts: clients that own the data, a relay that forwards updates, and storage that keeps snapshots. Decisions behind it are in ADR-012.

## Components

```mermaid
flowchart LR
  ios[iOS app] --> relay
  android[Android app] --> relay
  web[Web app] --> relay
  relay[Relay] --> store[(Snapshot store)]
  relay --> search[Search indexer]
  store --> search
```

### Clients

Each client keeps every note as a Yjs document in local storage, with a queue of updates not yet sent. The UI never waits for the network.

### Relay

A stateless WebSocket service. It authenticates the device, forwards each update to the user's other devices, and appends it to the note's log.

### Storage

Logs are compacted into snapshots every night. A snapshot plus the log since then rebuilds any note.

## Sync

```mermaid
sequenceDiagram
  participant Client
  participant Relay
  participant Store
  Client->>Relay: hello (last seen version)
  Relay->>Store: updates since version
  Store-->>Relay: missing updates
  Relay-->>Client: missing updates
  Client->>Relay: queued local updates
  Relay->>Store: append
```

### Ordering

There is none to keep: Yjs updates merge in any order. The relay only guarantees each update arrives at least once; applying one twice is harmless.

## Limits

| Limit | Value | Why |
|---|---:|---|
| Note size | 5 MB | Load time on older phones |
| Devices per user | 10 | Fan-out cost on the relay |
| Offline queue | 30 days | After that the client asks for a full snapshot |
