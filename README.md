# Larkspur Core Banking API

Core banking backend for Larkspur Bank (a fictional digital bank): customer
accounts, a double-entry ledger, transfers, merchant payments and refunds,
card tokenization, FX conversion, statements and reconciliation.

## Stack

- Python 3.11, FastAPI, SQLAlchemy 2.0 on PostgreSQL
- MongoDB for the audit trail and the notification outbox
- A small C library (`native/iso8583`) for decoding card authorization messages

## Layout

| Path | Purpose |
|---|---|
| `larkspur/core` | Money, PAN, pagination, errors, password hashing and JWT |
| `larkspur/db` | Engine, `session_scope` unit of work, MongoDB access |
| `larkspur/models` | ORM models |
| `larkspur/auth` | Login with lockout, bearer auth, role checks |
| `larkspur/accounts` | Account queries with ownership checks |
| `larkspur/ledger` | Balanced double-entry postings |
| `larkspur/transfers`, `larkspur/payments` | Money movement APIs |
| `larkspur/cards` | Card registration and tokenization |
| `larkspur/fx` | FX provider client and conversion |
| `larkspur/reports`, `larkspur/statements` | Streaming exports and statements |
| `larkspur/reconciliation` | Settlement file matching |
| `native/iso8583` | ISO 8583 message parser |

## Engineering rules

- Money is `Decimal`, never `float`.
- Every write runs inside `session_scope` / `get_db`, which roll back on error.
- Customers can only see their own accounts: use `AccountRepository.get_owned`.
- Privileged routes use `require_roles(...)`.
- Secrets come from the environment (`.env.example`), never from code.
- Logs are JSON and redact card numbers, passwords and tokens.
- Clients never see stack traces; they get an error code and a correlation id.

## Running locally

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in local values
uvicorn larkspur.main:app --reload
pytest
```
