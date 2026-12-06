# API

| Field | Value |
|---|---|
| Owner | Backend team |
| Status | {proposed} |
| Base URL | `https://api.fieldnote.example/v2` |

A small REST API for everything that isn't live sync: accounts, sharing and exports. Live sync goes over the relay (see [Architecture](architecture.md#sync)).

## Authentication

Every request sends a bearer token from the device login. Tokens last 30 days and refresh silently.

```http
GET /v2/notes?updated_since=2026-12-01T00:00:00Z
Authorization: Bearer <token>
```

## Endpoints

| Method | Path | Does |
|---|---|---|
| `GET` | `/notes` | List notes, newest first |
| `GET` | `/notes/{id}/snapshot` | Download a note's latest snapshot |
| `POST` | `/notes/{id}/share` | Share a note by email |
| `POST` | `/exports` | Start an export of every note as Markdown |
| `GET` | `/exports/{id}` | Export status and download link |

### Exports

Exports run in the background. Poll the status; the link lasts 24 hours.

```json
{ "id": "exp_81f", "status": "ready", "url": "https://files.fieldnote.example/exp_81f.zip", "expires_at": "2026-12-07T10:00:00Z" }
```

## Errors

| Code | Meaning | Client should |
|---:|---|---|
| 401 | Token expired | Refresh and retry once |
| 409 | Note was deleted on another device | Ask before restoring |
| 413 | Note over 5 MB | Suggest splitting the note |
| 429 | Too many requests | Back off for `Retry-After` seconds |
