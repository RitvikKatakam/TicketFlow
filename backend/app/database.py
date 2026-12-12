import os

import psycopg2
from psycopg2.extras import RealDictCursor


def connect():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is required. Copy .env.example to .env and configure it.")
    return psycopg2.connect(database_url, cursor_factory=RealDictCursor)


def fetch_ticket(cursor, ticket_id, customer_id=None):
    query = """
        SELECT t.id, t.title, t.description, t.customer_name, t.customer_email,
               t.priority, t.status, t.category, t.assigned_to, t.created_at,
               t.updated_at, a.name AS assigned_name
        FROM tickets t
        LEFT JOIN users a ON a.id = t.assigned_to
        WHERE t.id = %s
    """
    values = [ticket_id]
    if customer_id is not None:
        query += " AND t.customer_id = %s"
        values.append(customer_id)
    cursor.execute(query, values)
    row = cursor.fetchone()
    if row is None:
        return None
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
