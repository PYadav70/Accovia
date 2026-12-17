# Alcovia — assistant tool service

A FastAPI service implementing the eight take-home tools, without an LLM or UI. Python 3.11+; run from the repository root.

```sh
python -m pip install -r requirements.txt
python -m uvicorn app.main:app
```

Swagger: http://127.0.0.1:8000/docs. `GET /tools` lists names, descriptions and argument schemas (`parameters`). `POST /tools/<name>` accepts `caller_id`, `role`, `args`; responses use the specified `ok/data` or `ok/error` envelope. `POST /reset` restores fixtures and clears the action log. Run tests with `python -m pytest -q`.

## Findings and decisions

- Identity is supplied by the authenticated upstream app, not verified by this standalone service. Check role/ID and student membership before returning records. Unknown or inaccessible targets are indistinguishable (`forbidden`); known accessible missing roadmap is `not_found`. No matches or missing progress return empty lists. Explicit IDs are required; use list_students to resolve ambiguous names. Names are trimmed and matched case-insensitively.
- All roles receive family-safe session summaries only, never internal notes (including embedded prompt injection), phone numbers or logging identities. Internal FAQs are coach-only; newest duplicate question wins. FAQ search uses deterministic token overlap, expanded synonyms and a conservative relevance threshold; it is not semantic search and may miss paraphrases.
- Compare timezone-aware timestamps against meta.now, never wall time. Upcoming means future scheduled; past means earlier start regardless of stale status. Unfiltered includes cancelled records. Normalize stored day/month/year progress dates and lowercase student IDs; ranges are inclusive. Roadmap and progress may disagree (ST002); return each recorded source without inventing a resolution.
- Rescheduling uses current FAQ policy: 12 hours notice on both original and new start, maximum three successful moves per student per current local calendar month. Refuse past/cancelled/completed sessions, paused students, same time, naive timestamps, winter break and overlapping scheduled student/mentor sessions. No invented working-hour restrictions. All authorized roles can request actions; coach task reasons are free text because no enum is specified.
- Successful actions append one JSON line to root actions_log.jsonl, including request and result. No messages are sent. Session changes live in memory; restart/reset clears changes and log. Single process with a lock serializes calls/reset; production would require authenticated ingress, protected reset/log access and durable transactional storage. Never expose this demo directly to untrusted clients.

## Layout
`app/main.py` dispatches validated requests via `registry.py`; `permissions.py` centralizes access checks; `tools/` contains read/action logic; `datastore.py` loads original fixtures. Tests cover samples, exhaustive cross-role scope checks, privacy, malformed inputs, dates, policies, conflicts, mutation and reset. AI coding assistance was used; hidden tests have not been run.
