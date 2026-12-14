# SPEC (fill this in during the first 20 minutes)

## Goal
One sentence.

## MUST (acceptance criteria — each one testable)
- [ ] ...

## SHOULD
- [ ] ...

## STRETCH (only after MUST works and is deployed)
- [ ] ...

## Explicitly out of scope
- ...

## Data model
| Table | Columns |
|---|---|

## API contract
| Method | Path | Request | Response | Errors |
|---|---|---|---|---|
| POST | /api/notes/{id}/ask | `{question}` 1–500 chars | `{mode, provider, result:{answer, found}}` | 404 note missing, 422 bad question, 502 provider failure |

## Run / test commands
- `cd backend && python -m pytest -q`
- `cd frontend && npm run build`
