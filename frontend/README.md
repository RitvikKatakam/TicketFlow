# Support Desk: Frontend

React (Vite) + React Router. No UI library; plain CSS.

## Run locally
```bash
npm install
npm run dev          # http://localhost:5173
```
`/api/*` is proxied to `http://localhost:5000` (see `vite.config.js`).
To point at a hosted API instead, set `VITE_API_URL` (see `.env.example`).

## Features
- Login with role-based UI (agents see everything; customers see only their own tickets and a limited form)
- Dashboard: status/priority badges, search, filters (status, priority, category, assignee), pagination, status and category analytics
- Ticket detail: progress stepper, agent controls (status, priority, assignee), comments, status history log
- Create ticket form (customer name and email are prefilled and locked for customers)

## API contract the frontend expects
All requests send `Authorization: Bearer <token>`. Errors: non-2xx with `{ "message": "..." }`.

| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/login` | body `{email, password}` returns `{token, user:{id,name,email,role}}`, role is `agent` or `customer` |
| GET | `/api/agents` | `[{id, name}]` (agents only) |
| GET | `/api/tickets/stats` | `{byStatus:{Open:3,...}, byCategory:{Billing:2,...}}`, scoped to the caller |
| GET | `/api/tickets` | query: `q, status, priority, category, assignee (agent id or "unassigned"), page, limit` returns `{tickets, total, page, pages}` |
| POST | `/api/tickets` | body `{title, description, customerName, customerEmail, priority, category}` returns the ticket |
| GET | `/api/tickets/:id` | ticket plus `comments[]` and `history[]` |
| PATCH | `/api/tickets/:id` | agents only: `{status?, priority?, assignedTo?}` (`assignedTo: null` unassigns); write a history row for each change |
| POST | `/api/tickets/:id/comments` | body `{body}` |

Ticket shape:
```json
{
  "id": "...", "title": "", "description": "", "customerName": "", "customerEmail": "",
  "priority": "Low|Medium|High|Urgent",
  "status": "Open|In Progress|Awaiting Customer|Resolved|Closed",
  "category": "Billing|Technical|Account|General",
  "assignedTo": { "id": "...", "name": "..." },
  "createdAt": "ISO date",
  "comments": [{ "author": {"name": ""}, "body": "", "createdAt": "" }],
  "history": [{ "by": {"name": ""}, "field": "status", "from": "Open", "to": "In Progress", "at": "" }]
}
```
`_id` is accepted anywhere `id` is (Mongo-friendly).

## Design notes / trade-offs
- Filtering, search and pagination are server-side so the list scales; search is debounced (300 ms).
- Token is kept in `localStorage` for simplicity; an httpOnly cookie would be safer.
- Role checks in the UI are for convenience only; the API must enforce them.

## With more time
- Optimistic updates, toasts, and a ticket edit view for title/description
- Tests (Vitest + Testing Library) and TypeScript
- Real-time updates via SSE/WebSocket
