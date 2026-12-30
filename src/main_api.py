"""
FastAPI backend for controlled access to the CRM database.

Run:
    uvicorn src.main_api:app --reload

API documentation:
    http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from src import database
from src.webhooks import router as accounts_router


class AuditLogCreate(BaseModel):
    user_request: str = Field(min_length=1, max_length=500)
    detected_intent: str = Field(min_length=1, max_length=100)
    selected_tool: str = Field(min_length=1, max_length=100)
    result_status: str = Field(min_length=1, max_length=50)
    details: str = Field(default="", max_length=1000)


app = FastAPI(
    title="AI Agent CRM Integration Prototype API",
    description=(
        "Controlled API endpoints for reading synthetic CRM data "
        "and recording agent audit activity."
    ),
    version="1.2.0",
)


app.include_router(accounts_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/customers/search")
def search_customers(
    query: str = Query(
        ...,
        min_length=1,
        max_length=100,
        description="Customer name or ID",
    ),
):
    results = database.search_customers(query.strip())

    return {
        "query": query,
        "count": len(results),
        "results": results,
    }


@app.get("/customers/overdue")
def get_overdue_customers():
    results = database.get_overdue_customers()

    return {
        "count": len(results),
        "results": results,
    }


@app.get("/customers/{customer_id}")
def get_customer(customer_id: str):
    customer = database.get_customer_by_id(
        customer_id.strip().upper()
    )

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found",
        )

    return customer


@app.get("/customers/{customer_id}/summary")
def get_customer_summary(customer_id: str):
    summary = database.get_customer_summary(
        customer_id.strip().upper()
    )

    if summary is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found",
        )

    return summary


@app.post("/audit-logs", status_code=201)
def create_audit_log(entry: AuditLogCreate):
    database.add_audit_log(
        user_request=entry.user_request,
        detected_intent=entry.detected_intent,
        selected_tool=entry.selected_tool,
        result_status=entry.result_status,
        details=entry.details,
    )

    return {
        "status": "created",
        "message": "Audit log entry recorded",
    }


@app.get("/audit-logs")
def get_audit_logs(
    limit: int = Query(
        default=50,
        ge=1,
        le=200,
        description="Maximum number of entries to return",
    ),
):
    results = database.get_audit_logs(limit)

    return {
        "count": len(results),
        "results": results,
    }
