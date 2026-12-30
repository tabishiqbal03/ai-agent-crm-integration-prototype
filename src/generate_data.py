"""
Generate synthetic CRM data and save it to a local SQLite database.

Run:
    python src/generate_data.py
"""

import random
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "crm_database.db"

RANDOM_SEED = 42

FIRST_NAMES = [
    "Sarah",
    "James",
    "Emma",
    "Liam",
    "Olivia",
    "Noah",
    "Ava",
    "Ethan",
    "Sophia",
    "Mason",
    "Isabella",
    "Lucas",
    "Mia",
    "Aiden",
    "Charlotte",
    "Jack",
    "Amelia",
    "Ryan",
    "Grace",
    "Daniel",
]

LAST_NAMES = [
    "Murphy",
    "Kelly",
    "Byrne",
    "Ryan",
    "OConnor",
    "Walsh",
    "Smith",
    "Doyle",
    "McCarthy",
    "Gallagher",
    "Brennan",
    "Kennedy",
    "Lynch",
    "Fitzgerald",
    "Nolan",
    "Quinn",
    "Reilly",
    "Hughes",
    "Farrell",
    "Ward",
]

PLAN_TYPES = [
    "Basic",
    "Standard",
    "Premium",
    "Enterprise",
]

ACCOUNT_STATUSES = [
    "Active",
    "Suspended",
    "Cancelled",
    "Trial",
]

NOTE_TEMPLATES = [
    "Customer requested pricing details for an upgrade.",
    "Reported login issues, resolved by support.",
    "Asked about an invoice discrepancy.",
    "Positive service feedback and possible upsell opportunity.",
    "Multiple missed payments and flagged for review.",
    "New customer currently completing onboarding.",
    "Requested cancellation and received a retention offer.",
    "No recent activity recorded on the account.",
]


def determine_risk_level(
    account_status: str,
    outstanding_balance: float,
    support_ticket_count: int,
) -> str:
    if (
        account_status == "Suspended"
        or outstanding_balance > 500
        or support_ticket_count >= 9
    ):
        return "High"

    if (
        account_status == "Cancelled"
        or outstanding_balance > 200
        or support_ticket_count >= 5
    ):
        return "Medium"

    return "Low"


def build_customer(index: int) -> dict:
    first_name = random.choice(FIRST_NAMES)
    last_name = random.choice(LAST_NAMES)

    name = f"{first_name} {last_name}"
    email = (
        f"{first_name.lower()}."
        f"{last_name.lower()}{index}@example.com"
    )

    plan_type = random.choice(PLAN_TYPES)
    account_status = random.choice(ACCOUNT_STATUSES)
    monthly_spend = round(random.uniform(15, 500), 2)

    if account_status == "Trial":
        outstanding_balance = round(
            random.uniform(0, 100),
            2,
        )
    else:
        outstanding_balance = round(
            random.uniform(0, 800),
            2,
        )

    overdue = int(
        outstanding_balance > 500
        and account_status != "Cancelled"
    )

    support_ticket_count = random.randint(0, 12)

    risk_level = determine_risk_level(
        account_status=account_status,
        outstanding_balance=outstanding_balance,
        support_ticket_count=support_ticket_count,
    )

    return {
        "customer_id": f"CUST{index:03d}",
        "name": name,
        "email": email,
        "plan_type": plan_type,
        "account_status": account_status,
        "monthly_spend": monthly_spend,
        "outstanding_balance": outstanding_balance,
        "overdue": overdue,
        "support_ticket_count": support_ticket_count,
        "risk_level": risk_level,
        "notes": random.choice(NOTE_TEMPLATES),
    }


def create_database(num_customers: int = 40) -> None:
    random.seed(RANDOM_SEED)

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    customers = [
        build_customer(index)
        for index in range(1, num_customers + 1)
    ]

    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.cursor()

        cursor.execute(
            "DROP TABLE IF EXISTS customers"
        )

        cursor.execute(
            "DROP TABLE IF EXISTS audit_logs"
        )

        cursor.execute(
            "DROP TABLE IF EXISTS accounts_events"
        )

        cursor.execute(
            """
            CREATE TABLE customers (
                customer_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                plan_type TEXT NOT NULL,
                account_status TEXT NOT NULL,
                monthly_spend REAL NOT NULL,
                outstanding_balance REAL NOT NULL,
                overdue INTEGER NOT NULL,
                support_ticket_count INTEGER NOT NULL,
                risk_level TEXT NOT NULL,
                notes TEXT
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                user_request TEXT NOT NULL,
                detected_intent TEXT NOT NULL,
                selected_tool TEXT NOT NULL,
                result_status TEXT NOT NULL,
                details TEXT
            )
            """
        )

        cursor.executemany(
            """
            INSERT INTO customers (
                customer_id,
                name,
                email,
                plan_type,
                account_status,
                monthly_spend,
                outstanding_balance,
                overdue,
                support_ticket_count,
                risk_level,
                notes
            )
            VALUES (
                :customer_id,
                :name,
                :email,
                :plan_type,
                :account_status,
                :monthly_spend,
                :outstanding_balance,
                :overdue,
                :support_ticket_count,
                :risk_level,
                :notes
            )
            """,
            customers,
        )

        cursor.execute(
            """
            CREATE INDEX idx_customers_name
            ON customers (name)
            """
        )

        cursor.execute(
            """
            CREATE INDEX idx_customers_overdue
            ON customers (overdue)
            """
        )

        cursor.execute(
            """
            CREATE INDEX idx_customers_risk_level
            ON customers (risk_level)
            """
        )

    print(
        f"Created {num_customers} synthetic customers "
        f"in {DB_PATH}"
    )


if __name__ == "__main__":
    create_database()
