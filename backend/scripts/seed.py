from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import bcrypt
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import connect

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

USERS = [
    ("00000000-0000-4000-8000-000000000001", "Asha Rao", "agent1@example.com", "Agent@123", "agent"),
    ("00000000-0000-4000-8000-000000000002", "Dev Patel", "agent2@example.com", "Agent@123", "agent"),
    ("00000000-0000-4000-8000-000000000003", "Priya Shah", "customer1@example.com", "Customer@123", "customer"),
    ("00000000-0000-4000-8000-000000000004", "Sam Lee", "customer2@example.com", "Customer@123", "customer"),
]

TITLES = [
    "Invoice charged twice", "Cannot reset password", "Account locked after login",
    "Payment receipt missing", "Mobile app keeps crashing", "Update billing address",
    "Unable to download statement", "Refund status request", "Two-factor code not arriving",
    "Subscription cancellation", "Unexpected service charge", "Profile email change",
    "Dashboard loading slowly", "Incorrect invoice total", "Need help with account access",
    "Exported report is blank", "Plan upgrade not applied", "Notification preferences",
    "Failed card verification", "Request account data export", "Desktop app sign-in issue",
    "Tax details on invoice", "Session expires too quickly", "Add a second workspace",
    "Service availability question",
]
STATUSES = ["Open", "In Progress", "Awaiting Customer", "Resolved", "Closed"]
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
CATEGORIES = ["Billing", "Technical", "Account", "General"]
AGENT_IDS = [USERS[0][0], USERS[1][0]]
CUSTOMER_IDS = [USERS[2][0], USERS[3][0]]


def ticket_id(number):
    return f"10000000-0000-4000-8000-{number:012d}"


def seed():
    with connect() as connection:
        with connection.cursor() as cursor:
            for user_id, name, email, password, role in USERS:
                password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
                cursor.execute(
                    """
                    INSERT INTO users (id, name, email, password_hash, role)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        name = EXCLUDED.name, email = EXCLUDED.email,
                        password_hash = EXCLUDED.password_hash, role = EXCLUDED.role
                    """,
                    (user_id, name, email, password_hash, role),
                )

            now = datetime.now(timezone.utc)
            for index, title in enumerate(TITLES):
                number = index + 1
                customer_index = 0 if number % 2 else 1
                assigned_to = None if number % 5 == 0 else AGENT_IDS[index % 2]
                status = "In Progress" if number == 1 else STATUSES[index % len(STATUSES)]
                created_at = now - timedelta(days=number)
                customer = USERS[customer_index + 2]
                cursor.execute(
                    """
                    INSERT INTO tickets
                        (id, title, description, customer_id, customer_name, customer_email,
                         priority, status, category, assigned_to, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title, description = EXCLUDED.description,
                        customer_id = EXCLUDED.customer_id, customer_name = EXCLUDED.customer_name,
                        customer_email = EXCLUDED.customer_email, priority = EXCLUDED.priority,
                        status = EXCLUDED.status, category = EXCLUDED.category,
                        assigned_to = EXCLUDED.assigned_to
                    """,
                    (
                        ticket_id(number),
                        title,
                        f"The customer needs help with: {title.lower()}. Please investigate and share the next steps.",
                        customer[0],
                        customer[1],
                        customer[2],
                        PRIORITIES[index % len(PRIORITIES)],
                        status,
                        CATEGORIES[index % len(CATEGORIES)],
                        assigned_to,
                        created_at,
                        created_at,
                    ),
                )

            comments = [
                (1, "20000000-0000-4000-8000-000000000001", USERS[2][0], "I noticed both charges on today's statement."),
                (1, "20000000-0000-4000-8000-000000000002", USERS[0][0], "Thanks for flagging this. I am checking the payment records."),
                (2, "20000000-0000-4000-8000-000000000003", USERS[1][0], "Please try the password reset link again; I have refreshed it."),
                (3, "20000000-0000-4000-8000-000000000004", USERS[2][0], "I can provide a screenshot if helpful."),
            ]
            for number, comment_uuid, author_id, comment in comments:
                cursor.execute(
                    """
                    INSERT INTO ticket_comments (id, ticket_id, author_id, body)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET body = EXCLUDED.body
                    """,
                    (comment_uuid, ticket_id(number), author_id, comment),
                )

            history = [
                (1, "30000000-0000-4000-8000-000000000001", "status", "Open", "In Progress"),
                (1, "30000000-0000-4000-8000-000000000002", "assignedTo", "Unassigned", "Asha Rao"),
                (2, "30000000-0000-4000-8000-000000000003", "priority", "Low", "Medium"),
                (3, "30000000-0000-4000-8000-000000000004", "status", "Open", "Awaiting Customer"),
            ]
            for number, history_uuid, field, previous, current in history:
                cursor.execute(
                    """
                    INSERT INTO ticket_history (id, ticket_id, changed_by, field, from_value, to_value)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        from_value = EXCLUDED.from_value, to_value = EXCLUDED.to_value
                    """,
                    (history_uuid, ticket_id(number), USERS[0][0], field, previous, current),
                )
    print(f"Seeded {len(USERS)} demo users, {len(TITLES)} tickets, comments, and history.")


if __name__ == "__main__":
    seed()
