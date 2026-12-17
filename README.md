# Alcovia — Assistant Tool Service

A FastAPI backend implementing eight secure assistant tools with role-based authorization, input validation, privacy protection, and deterministic business logic. No LLM or UI is required.

## Setup and Usage

Requires Python 3.11+. Run from the repository root:

```sh
python -m pip install -r requirements.txt
python -m uvicorn app.main:app
```

Swagger UI: http://127.0.0.1:8000/docs

- `GET /tools` — Lists tool names, descriptions, and argument schemas.
- `POST /tools/<name>` — Executes a tool using `caller_id`, `role`, and `args`.
- `POST /reset` — Restores original data and clears the action log.

Responses follow the specified `ok/data` or `ok/error` format.

## Testing

```sh
python -m pytest -q
```

All 52 automated tests passed locally, covering sample calls, authorization, privacy, input validation, date handling, FAQ policies, scheduling conflicts, mutations, and reset functionality.

## Findings and Design Decisions

- **Authorization:** Teens, parents, and coaches can access only authorized student records. Sensitive fields and internal notes are excluded.
- **Data inconsistencies:** Normalized inconsistent dates, student IDs, and names. Conflicting roadmap and progress records are preserved.
- **FAQ search:** Uses keyword matching and synonyms, prioritizes recent policies, and restricts internal FAQs to coaches.
- **Rescheduling:** Enforces 12-hour notice for both original and new session times, monthly limits, availability, and conflict checks.
- **Time handling:** Uses the fixed timestamp from `meta.json` for deterministic results.
- **State management:** Successful actions are recorded in `actions_log.jsonl`. Session changes are maintained in memory. Restart or reset clears changes and logs.
- **Limitations:** Authentication is assumed to be handled upstream. FAQ matching is rule-based. Production deployment would require durable storage and authenticated endpoints.

## Project Structure

- `app/main.py` — API endpoints and request dispatch.
- `app/registry.py` — Tool registration and discovery.
- `app/permissions.py` — Centralized authorization.
- `app/schemas.py` — Input validation.
- `app/tools/` — Read and action tools.
- `app/datastore.py` — Data loading and state management.
- `data/` — Original dataset.
- `tests/` — Automated tests.

AI coding assistance was used during development. All local tests passed; hidden evaluation tests have not been run.