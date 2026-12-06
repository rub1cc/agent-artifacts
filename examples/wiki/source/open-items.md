# Open items

| Field | Value |
|---|---|
| Owner | Platform team |
| Updated | 2026-12-06 |

Questions without an answer yet, known risks, and gaps between the design and what's built. Each has an ID to reference in tickets.

## Questions

| ID | Status | Question | Owner |
|---|---|---|---|
| Q-1 | {open} | Should shared notes sync live, or only on open? | Product |
| Q-2 | {resolved} | Do we keep version history after compaction? Yes, 90 days | Sync team |
| Q-3 | {open} | Which export formats beyond Markdown? | Product |

## Risks

| ID | Status | Risk | Mitigation |
|---|---|---|---|
| R-1 | {open} | Large notes load slowly on old Android phones | Lazy-load history |
| R-2 | {accepted} | Relay outage delays sync | Clients queue; nothing is lost |

## Gaps

- [x] Relay forwards updates between devices
- [x] Nightly compaction
- [ ] Shared notes over the relay (Q-1)
- [ ] Export to PDF (Q-3)
