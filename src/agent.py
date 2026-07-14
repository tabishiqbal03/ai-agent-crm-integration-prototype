"""
Rules-based CRM agent.

The agent reads a plain-English request, detects the user's intent,
selects one approved API tool, calls the FastAPI backend, and records
the action through the audit-log API.

The agent does not access SQLite directly.
"""

import re

from src import api_client


CUSTOMER_ID_PATTERN = re.compile(
    r"\bCUST\d+\b",
    re.IGNORECASE,
)


def detect_intent(text: str) -> dict:
    """
    Detect the user's intent and extract any relevant entity.
    """
    lowered = text.lower().strip()

    id_match = CUSTOMER_ID_PATTERN.search(text)
    customer_id = (
        id_match.group(0).upper()
        if id_match
        else None
    )

    if "overdue" in lowered:
        return {
            "intent": "list_overdue",
            "entity": None,
        }

    if "summar" in lowered:
        return {
            "intent": "summarize_customer",
            "entity": customer_id,
        }

    if (
        "health" in lowered
        or "api status" in lowered
        or "status of the api" in lowered
    ):
        return {
            "intent": "health_check",
            "entity": None,
        }

    if "audit" in lowered or "log" in lowered:
        return {
            "intent": "view_audit_logs",
            "entity": None,
        }

    search_keywords = [
        "find",
        "search",
        "look up",
        "lookup",
    ]

    if any(
        keyword in lowered
        for keyword in search_keywords
    ):
        search_term = (
            customer_id
            or extract_search_term(text)
        )

        return {
            "intent": "search_customer",
            "entity": search_term,
        }

    if customer_id:
        return {
            "intent": "get_customer",
            "entity": customer_id,
        }

    return {
        "intent": "unknown",
        "entity": None,
    }


def extract_search_term(text: str) -> str:
    """
    Remove common instruction words and return a likely search term.
    """
    stopwords = {
        "find",
        "search",
        "for",
        "customer",
        "customers",
        "with",
        "look",
        "up",
        "lookup",
        "the",
        "a",
        "id",
        "named",
        "called",
    }

    words = re.findall(
        r"[A-Za-z0-9]+",
        text,
    )

    keywords = [
        word
        for word in words
        if word.lower() not in stopwords
    ]

    if keywords:
        return " ".join(keywords)

    return text.strip()


def select_tool(intent: str) -> str:
    """
    Map an intent to an approved API client function.
    """
    mapping = {
        "list_overdue": "get_overdue_customers",
        "summarize_customer": "get_customer_summary",
        "search_customer": "search_customers",
        "get_customer": "get_customer",
        "health_check": "health_check",
        "view_audit_logs": "get_audit_logs",
    }

    return mapping.get(
        intent,
        "none",
    )


def record_audit_log(
    user_request: str,
    intent: str,
    tool: str,
    status: str,
    result: dict,
) -> str:
    """
    Record the agent action through the FastAPI audit endpoint.

    Returns a short status so audit failures do not hide the main
    agent result.
    """
    try:
        api_client.create_audit_log(
            user_request=user_request,
            detected_intent=intent,
            selected_tool=tool,
            result_status=status,
            details=str(result)[:1000],
        )
        return "recorded"

    except Exception as exc:
        return f"failed: {exc}"


def run_agent(user_request: str) -> dict:
    """
    Detect intent, call the selected API tool, and log the action.
    """
    cleaned_request = user_request.strip()

    if not cleaned_request:
        return {
            "user_request": user_request,
            "detected_intent": "unknown",
            "selected_tool": "none",
            "status": "error",
            "result": {
                "error": "Please enter a request."
            },
            "audit_status": "not_recorded",
        }

    intent_info = detect_intent(
        cleaned_request
    )

    intent = intent_info["intent"]
    entity = intent_info["entity"]
    tool = select_tool(intent)

    status = "success"
    result = None

    try:
        if tool == "get_overdue_customers":
            result = api_client.get_overdue_customers()

        elif tool == "get_customer_summary":
            if not entity:
                raise ValueError(
                    "No customer ID found. "
                    "Try including a value such as CUST001."
                )

            result = api_client.get_customer_summary(
                entity
            )

        elif tool == "search_customers":
            if not entity:
                raise ValueError(
                    "No search term was found."
                )

            result = api_client.search_customers(
                entity
            )

        elif tool == "get_customer":
            if not entity:
                raise ValueError(
                    "No customer ID was found."
                )

            result = api_client.get_customer(
                entity
            )

        elif tool == "health_check":
            result = api_client.health_check()

        elif tool == "get_audit_logs":
            result = api_client.get_audit_logs()

        else:
            status = "no_matching_tool"
            result = {
                "message": (
                    "I could not match that request to an approved tool. "
                    "Try 'show overdue customers', "
                    "'summarise customer CUST001', "
                    "'find customer Sarah', "
                    "or 'check API health'."
                )
            }

    except Exception as exc:
        status = "error"
        result = {
            "error": str(exc)
        }

    audit_status = record_audit_log(
        user_request=cleaned_request,
        intent=intent,
        tool=tool,
        status=status,
        result=result,
    )

    return {
        "user_request": cleaned_request,
        "detected_intent": intent,
        "selected_tool": tool,
        "status": status,
        "result": result,
        "audit_status": audit_status,
    }


if __name__ == "__main__":
    while True:
        text = input(
            "\nAsk the CRM agent something "
            "(or type 'quit'): "
        )

        if text.lower().strip() == "quit":
            break

        print(run_agent(text))