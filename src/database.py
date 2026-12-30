"""
SQLite helper functions for the CRM project.

FastAPI endpoints use this module for all direct database access.
The agent communicates with the database only through the API.
"""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "crm_database.db"


def get_connection() -> sqlite3.Connection:
    """Return a configured SQLite connection."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def row_to_dict(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row is not None else None


def get_customer_by_id(customer_id: str) -> dict | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM customers
            WHERE customer_id = ?
            """,
            (customer_id,),
        ).fetchone()

    return row_to_dict(row)


def search_customers(query: str) -> list[dict]:
    """Search customers by partial name or customer ID."""
    like_query = f"%{query.lower()}%"

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM customers
            WHERE LOWER(name) LIKE ?
               OR LOWER(customer_id) LIKE ?
            ORDER BY name
            """,
            (like_query, like_query),
        ).fetchall()

    return [dict(row) for row in rows]


def get_overdue_customers() -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM customers
            WHERE overdue = 1
            ORDER BY outstanding_balance DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def get_customer_summary(customer_id: str) -> dict | None:
    """Build a short plain-English account summary."""
    customer = get_customer_by_id(customer_id)

    if customer is None:
        return None

    outstanding_balance = customer["outstanding_balance"]

    if customer["overdue"]:
        balance_text = (
            f"They have an overdue balance of "
            f"{outstanding_balance:.2f}."
        )
    elif outstanding_balance > 0:
        balance_text = (
            f"They have an outstanding balance of "
            f"{outstanding_balance:.2f}, which is not currently overdue."
        )
    else:
        balance_text = "They have no outstanding balance."

    summary_text = (
        f"{customer['name']} ({customer['customer_id']}) is on the "
        f"{customer['plan_type']} plan with account status "
        f"'{customer['account_status']}'. "
        f"Their monthly spend is approximately "
        f"{customer['monthly_spend']:.2f}. "
        f"{balance_text} "
        f"Risk level: {customer['risk_level']}. "
        f"Support tickets logged: "
        f"{customer['support_ticket_count']}."
    )

    return {
        "customer_id": customer["customer_id"],
        "summary": summary_text,
        "details": customer,
    }


def add_audit_log(
    user_request: str,
    detected_intent: str,
    selected_tool: str,
    result_status: str,
    details: str = "",
) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO audit_logs (
                timestamp,
                user_request,
                detected_intent,
                selected_tool,
                result_status,
                details
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                user_request,
                detected_intent,
                selected_tool,
                result_status,
                details,
            ),
        )


def get_audit_logs(limit: int = 50) -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM audit_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


def _ensure_accounts_events_table(connection: sqlite3.Connection) -> None:
    # Existing demo databases can use the webhook without regeneration.
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts_events (
            event_id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            invoice_id TEXT NOT NULL,
            amount_minor INTEGER NOT NULL,
            currency TEXT NOT NULL,
            received_at TEXT NOT NULL,
            review_status TEXT NOT NULL DEFAULT 'pending_review'
        )
        """
    )


def record_accounts_event(event: dict) -> str:
    """Save an event and its audit entry together, without modifying the customer."""
    with closing(get_connection()) as connection, connection:
        # Serialize the duplicate check and insert, including concurrent retries.
        connection.execute("BEGIN IMMEDIATE")
        _ensure_accounts_events_table(connection)
        existing = connection.execute(
            "SELECT * FROM accounts_events WHERE event_id = ?",
            (event["event_id"],),
        ).fetchone()

        if existing is not None:
            matches = all(existing[key] == value for key, value in event.items())
            return "duplicate" if matches else "conflict"

        customer = connection.execute(
            "SELECT 1 FROM customers WHERE customer_id = ?",
            (event["customer_id"],),
        ).fetchone()
        if customer is None:
            return "unknown_customer"

        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        connection.execute(
            """
            INSERT INTO accounts_events (
                event_id, event_type, customer_id, invoice_id,
                amount_minor, currency, received_at
            ) VALUES (
                :event_id, :event_type, :customer_id, :invoice_id,
                :amount_minor, :currency, :received_at
            )
            """,
            {**event, "received_at": timestamp},
        )
        connection.execute(
            """
            INSERT INTO audit_logs (
                timestamp, user_request, detected_intent, selected_tool,
                result_status, details
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp, f"Accounts event {event['event_id']}", event["event_type"],
                "accounts_webhook", "pending_review", json.dumps(event),
            ),
        )
        return "queued"


def get_accounts_events(limit: int = 50) -> list[dict]:
    with closing(get_connection()) as connection, connection:
        _ensure_accounts_events_table(connection)
        rows = connection.execute(
            """
            SELECT * FROM accounts_events
            WHERE review_status = 'pending_review'
            ORDER BY received_at DESC, event_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
