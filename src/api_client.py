"""
Thin wrapper around requests for calling the FastAPI backend.

The agent uses these functions for controlled access to CRM data
and audit logging.

Make sure the API is running first:
    uvicorn src.main_api:app --reload
"""

import requests

BASE_URL = "http://127.0.0.1:8000"
TIMEOUT_SECONDS = 5


def _handle_response(response: requests.Response) -> dict:
    response.raise_for_status()
    return response.json()


def health_check() -> dict:
    response = requests.get(
        f"{BASE_URL}/health",
        timeout=TIMEOUT_SECONDS,
    )
    return _handle_response(response)


def get_customer(customer_id: str) -> dict:
    response = requests.get(
        f"{BASE_URL}/customers/{customer_id}",
        timeout=TIMEOUT_SECONDS,
    )
    return _handle_response(response)


def search_customers(query: str) -> dict:
    response = requests.get(
        f"{BASE_URL}/customers/search",
        params={"query": query},
        timeout=TIMEOUT_SECONDS,
    )
    return _handle_response(response)


def get_overdue_customers() -> dict:
    response = requests.get(
        f"{BASE_URL}/customers/overdue",
        timeout=TIMEOUT_SECONDS,
    )
    return _handle_response(response)


def get_customer_summary(customer_id: str) -> dict:
    response = requests.get(
        f"{BASE_URL}/customers/{customer_id}/summary",
        timeout=TIMEOUT_SECONDS,
    )
    return _handle_response(response)


def create_audit_log(
    user_request: str,
    detected_intent: str,
    selected_tool: str,
    result_status: str,
    details: str = "",
) -> dict:
    payload = {
        "user_request": user_request,
        "detected_intent": detected_intent,
        "selected_tool": selected_tool,
        "result_status": result_status,
        "details": details,
    }

    response = requests.post(
        f"{BASE_URL}/audit-logs",
        json=payload,
        timeout=TIMEOUT_SECONDS,
    )

    return _handle_response(response)


def get_audit_logs(limit: int = 50) -> dict:
    response = requests.get(
        f"{BASE_URL}/audit-logs",
        params={"limit": limit},
        timeout=TIMEOUT_SECONDS,
    )
    return _handle_response(response)