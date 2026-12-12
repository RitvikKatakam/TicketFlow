# Python backend

FastAPI REST API backed by PostgreSQL and parameterized SQL. From the backend folder, activate a Python virtual environment, install `requirements.txt`, configure `.env`, initialize and seed the database, then run `python -m app`.

| Method | Path | Access |
|---|---|---|
| GET | `/api/health` | Public health check |
| POST | `/api/auth/login` | Public |
| GET | `/api/agents` | Agent |
| GET | `/api/tickets/stats` | Agent or own-customer scope |
| GET | `/api/tickets` | Agent or own-customer scope |
| POST | `/api/tickets` | Agent or customer |
| GET | `/api/tickets/:id` | Agent or ticket owner |
| PATCH | `/api/tickets/:id` | Agent |
| POST | `/api/tickets/:id/comments` | Agent or ticket owner |

Protected endpoints use `Authorization: Bearer <token>`. Tokens expire after seven days. The root README contains setup steps and demo account credentials.
