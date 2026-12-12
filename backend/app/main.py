import logging
import os
from contextlib import contextmanager
from typing import Literal
from uuid import UUID

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg2 import Error as PostgresError
from psycopg2.extras import RealDictCursor
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.auth import authenticate, create_token, require_agent, verify_password
from app.database import connect, fetch_ticket
from app.models import CommentBody, LoginBody, TicketCreateBody, TicketPatchBody

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STATUSES = ["Open", "In Progress", "Awaiting Customer", "Resolved", "Closed"]
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
CATEGORIES = ["Billing", "Technical", "Account", "General"]

app = FastAPI(title="Support Desk Ticket Tracker API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("CLIENT_ORIGIN", "http://localhost:5173")],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@contextmanager
def database_connection():
    connection = connect()
    try:
        with connection:
            yield connection
    finally:
        connection.close()


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, error: RequestValidationError):
    errors = error.errors()
    message = errors[0].get("msg", "Invalid request.") if errors else "Invalid request."
    if message.startswith("Value error, "):
        message = message.removeprefix("Value error, ")
    return JSONResponse(status_code=400, content={"message": message})


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, error: StarletteHTTPException):
    message = error.detail if isinstance(error.detail, str) else "Request failed."
    return JSONResponse(status_code=error.status_code, content={"message": message})


@app.exception_handler(PostgresError)
async def database_error_handler(request: Request, error: PostgresError):
    logger.exception("PostgreSQL request failed")
    if error.pgcode in {"22P02", "23503", "23514"}:
        return JSONResponse(status_code=400, content={"message": "The supplied data is invalid."})
    return JSONResponse(status_code=500, content={"message": "An unexpected server error occurred."})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, error: Exception):
    logger.exception("Unexpected API error")
    return JSONResponse(status_code=500, content={"message": "An unexpected server error occurred."})


def ticket_dict(row):
    return {
        "id": str(row["id"]),
        "title": row["title"],
        "description": row["description"],
        "customerName": row["customer_name"],
        "customerEmail": row["customer_email"],
        "priority": row["priority"],
        "status": row["status"],
        "category": row["category"],
        "assignedTo": (
            {"id": str(row["assigned_to"]), "name": row["assigned_name"]}
            if row["assigned_to"]
            else None
        ),
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def ticket_select():
    return """
        SELECT t.id, t.title, t.description, t.customer_name, t.customer_email,
               t.priority, t.status, t.category, t.assigned_to, t.created_at,
               t.updated_at, a.name AS assigned_name
        FROM tickets t
        LEFT JOIN users a ON a.id = t.assigned_to
    """


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/login")
def login(body: LoginBody):
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT id, name, email, password_hash, role FROM users WHERE lower(email) = lower(%s)",
                (str(body.email),),
            )
            user = cursor.fetchone()
    if user is None or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return {
        "token": create_token(user),
        "user": {
            "id": str(user["id"]),
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
        },
    }


@app.get("/api/agents")
def list_agents(user=Depends(require_agent)):
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("SELECT id, name FROM users WHERE role = 'agent' ORDER BY name")
            return [{"id": str(row["id"]), "name": row["name"]} for row in cursor.fetchall()]


@app.get("/api/tickets/stats")
def ticket_stats(user=Depends(authenticate)):
    visibility = " WHERE customer_id = %s" if user["role"] == "customer" else ""
    values = (user["id"],) if visibility else ()
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                f"SELECT status AS key, count(*)::int AS count FROM tickets{visibility} GROUP BY status",
                values,
            )
            status_rows = cursor.fetchall()
            cursor.execute(
                f"SELECT category AS key, count(*)::int AS count FROM tickets{visibility} GROUP BY category",
                values,
            )
            category_rows = cursor.fetchall()
    by_status = {status: 0 for status in STATUSES}
    by_category = {category: 0 for category in CATEGORIES}
    by_status.update({row["key"]: row["count"] for row in status_rows})
    by_category.update({row["key"]: row["count"] for row in category_rows})
    return {"byStatus": by_status, "byCategory": by_category}


@app.get("/api/tickets")
def list_tickets(
    user=Depends(authenticate),
    q: str = Query(default="", max_length=200),
    status: Literal["", "Open", "In Progress", "Awaiting Customer", "Resolved", "Closed"] = "",
    priority: Literal["", "Low", "Medium", "High", "Urgent"] = "",
    category: Literal["", "Billing", "Technical", "Account", "General"] = "",
    assignee: str = "",
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
):
    conditions = ["TRUE"]
    values = []
    if user["role"] == "customer":
        conditions.append("t.customer_id = %s")
        values.append(user["id"])
    if status:
        conditions.append("t.status = %s")
        values.append(status)
    if priority:
        conditions.append("t.priority = %s")
        values.append(priority)
    if category:
        conditions.append("t.category = %s")
        values.append(category)
    if q.strip():
        conditions.append("(t.title ILIKE %s OR t.customer_name ILIKE %s OR t.customer_email ILIKE %s)")
        search = f"%{q.strip()}%"
        values.extend([search, search, search])
    if user["role"] == "agent" and assignee:
        if assignee == "unassigned":
            conditions.append("t.assigned_to IS NULL")
        else:
            try:
                values.append(str(UUID(assignee)))
            except ValueError:
                raise HTTPException(status_code=400, detail="Assignee must be an agent id or 'unassigned'.")
            conditions.append(f"t.assigned_to = %s")

    where_clause = " AND ".join(conditions)
    offset = (page - 1) * limit
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(f"SELECT count(*)::int AS total FROM tickets t WHERE {where_clause}", values)
            total = cursor.fetchone()["total"]
            cursor.execute(
                f"{ticket_select()} WHERE {where_clause} "
                "ORDER BY t.created_at DESC, t.id DESC LIMIT %s OFFSET %s",
                [*values, limit, offset],
            )
            rows = cursor.fetchall()
    return {
        "tickets": [ticket_dict(row) for row in rows],
        "total": total,
        "page": page,
        "pages": (total + limit - 1) // limit,
    }


@app.post("/api/tickets", status_code=201)
def create_ticket(body: TicketCreateBody, user=Depends(authenticate)):
    if user["role"] == "customer":
        customer_id = user["id"]
        customer_name = user["name"]
        customer_email = user["email"]
    else:
        if not body.customerName or not body.customerEmail:
            raise HTTPException(status_code=400, detail="Customer name and email are required for agents.")
        customer_name = body.customerName
        customer_email = str(body.customerEmail).lower()
        with database_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    "SELECT id FROM users WHERE lower(email) = %s AND role = 'customer'",
                    (customer_email,),
                )
                customer = cursor.fetchone()
                customer_id = customer["id"] if customer else None

    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                INSERT INTO tickets
                    (title, description, customer_id, customer_name, customer_email, priority, category)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    body.title,
                    body.description,
                    customer_id,
                    customer_name,
                    customer_email,
                    body.priority,
                    body.category,
                ),
            )
            ticket_id = cursor.fetchone()["id"]
            cursor.execute(f"{ticket_select()} WHERE t.id = %s", (ticket_id,))
            return ticket_dict(cursor.fetchone())


@app.get("/api/tickets/{ticket_id}")
def get_ticket(ticket_id: UUID, user=Depends(authenticate)):
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            ticket = fetch_ticket(
                cursor,
                ticket_id,
                user["id"] if user["role"] == "customer" else None,
            )
            if ticket is None:
                raise HTTPException(status_code=404, detail="Ticket not found.")
            cursor.execute(
                """
                SELECT c.id, c.body, c.created_at, u.id AS author_id, u.name AS author_name
                FROM ticket_comments c JOIN users u ON u.id = c.author_id
                WHERE c.ticket_id = %s ORDER BY c.created_at ASC, c.id ASC
                """,
                (ticket_id,),
            )
            comments = [
                {
                    "id": str(row["id"]),
                    "author": {"id": str(row["author_id"]), "name": row["author_name"]},
                    "body": row["body"],
                    "createdAt": row["created_at"],
                }
                for row in cursor.fetchall()
            ]
            cursor.execute(
                """
                SELECT h.id, h.field, h.from_value, h.to_value, h.created_at,
                       u.id AS changed_by_id, u.name AS changed_by_name
                FROM ticket_history h JOIN users u ON u.id = h.changed_by
                WHERE h.ticket_id = %s ORDER BY h.created_at DESC, h.id DESC
                """,
                (ticket_id,),
            )
            history = [
                {
                    "id": str(row["id"]),
                    "by": {"id": str(row["changed_by_id"]), "name": row["changed_by_name"]},
                    "field": row["field"],
                    "from": row["from_value"],
                    "to": row["to_value"],
                    "at": row["created_at"],
                }
                for row in cursor.fetchall()
            ]
    return {**ticket, "comments": comments, "history": history}


@app.patch("/api/tickets/{ticket_id}")
def update_ticket(ticket_id: UUID, body: TicketPatchBody, user=Depends(require_agent)):
    supplied = body.model_fields_set
    if not supplied:
        raise HTTPException(status_code=400, detail="At least one field is required.")
    changes = body.model_dump(exclude_unset=True, by_alias=False)
    if any(changes.get(key) is None for key in ("status", "priority") if key in supplied):
        raise HTTPException(status_code=400, detail="Status and priority cannot be null.")
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                "SELECT id, status, priority, assigned_to FROM tickets WHERE id = %s FOR UPDATE",
                (ticket_id,),
            )
            current = cursor.fetchone()
            if current is None:
                raise HTTPException(status_code=404, detail="Ticket not found.")

            history = []
            update_values = []
            set_clauses = []
            for field in ("status", "priority"):
                if field in changes and changes[field] != current[field]:
                    set_clauses.append(f"{field} = %s")
                    update_values.append(changes[field])
                    history.append((field, current[field], changes[field]))

            if "assigned_to" in changes and changes["assigned_to"] != current["assigned_to"]:
                old_name = "Unassigned"
                if current["assigned_to"]:
                    cursor.execute("SELECT name FROM users WHERE id = %s", (current["assigned_to"],))
                    old_name = cursor.fetchone()["name"]
                new_name = "Unassigned"
                new_assignee = changes["assigned_to"]
                if new_assignee is not None:
                    cursor.execute(
                        "SELECT name FROM users WHERE id = %s AND role = 'agent'",
                        (new_assignee,),
                    )
                    agent = cursor.fetchone()
                    if agent is None:
                        raise HTTPException(status_code=400, detail="assignedTo must identify an agent.")
                    new_name = agent["name"]
                set_clauses.append("assigned_to = %s")
                update_values.append(new_assignee)
                history.append(("assignedTo", old_name, new_name))

            if set_clauses:
                cursor.execute(
                    f"UPDATE tickets SET {', '.join(set_clauses)}, updated_at = now() WHERE id = %s",
                    [*update_values, ticket_id],
                )
                for field, from_value, to_value in history:
                    cursor.execute(
                        """
                        INSERT INTO ticket_history (ticket_id, changed_by, field, from_value, to_value)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (ticket_id, user["id"], field, str(from_value), str(to_value)),
                    )
            updated = fetch_ticket(cursor, ticket_id)
    return updated


@app.post("/api/tickets/{ticket_id}/comments", status_code=201)
def create_comment(ticket_id: UUID, body: CommentBody, user=Depends(authenticate)):
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                INSERT INTO ticket_comments (ticket_id, author_id, body)
                SELECT t.id, %s, %s FROM tickets t
                WHERE t.id = %s AND (%s <> 'customer' OR t.customer_id = %s)
                RETURNING id, body, created_at
                """,
                (user["id"], body.body, ticket_id, user["role"], user["id"]),
            )
            comment = cursor.fetchone()
            if comment is None:
                raise HTTPException(status_code=404, detail="Ticket not found.")
    return {
        "id": str(comment["id"]),
        "author": {"id": user["id"], "name": user["name"]},
        "body": comment["body"],
        "createdAt": comment["created_at"],
    }
