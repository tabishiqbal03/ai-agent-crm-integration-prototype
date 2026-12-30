"""Receive signed notifications from a simulated accounts system."""

import hashlib
import hmac
import os
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from src import database

router = APIRouter(tags=["Accounts integration"])


class InvoiceOverdue(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    event_id: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    event_type: Literal["invoice.overdue"]
    customer_id: str = Field(pattern=r"^CUST[0-9]{3,}$", max_length=16)
    invoice_id: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    amount_minor: int = Field(gt=0, le=100_000_000)
    currency: Literal["EUR", "GBP", "USD"]


@router.post(
    "/webhooks/accounts",
    status_code=202,
    responses={200: {"description": "Already received"}, 409: {"description": "Conflicting event ID"}},
    # The original bytes are needed for signature verification, before parsing.
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": InvoiceOverdue.model_json_schema()}},
        },
    },
)
async def receive_accounts_event(
    request: Request,
    response: Response,
    x_webhook_signature: str | None = Header(default=None),
):
    secret = os.environ.get("CRM_WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(503, "Accounts webhook is not configured")

    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise HTTPException(415, "Expected application/json")

    # Limit the body while reading it, rather than trusting Content-Length.
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 8192:
            raise HTTPException(413, "Webhook payload exceeds 8 KB")
        body.extend(chunk)

    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not x_webhook_signature or not hmac.compare_digest(
        expected.encode(), x_webhook_signature.encode()
    ):
        raise HTTPException(401, "Invalid webhook signature")

    try:
        event = InvoiceOverdue.model_validate_json(bytes(body))
    except ValidationError:
        raise HTTPException(422, "Invalid or unsupported accounts event") from None

    result = await run_in_threadpool(database.record_accounts_event, event.model_dump())
    if result == "unknown_customer":
        raise HTTPException(404, "Customer not found")
    if result == "conflict":
        raise HTTPException(409, "Event ID already exists with different details")
    if result == "duplicate":
        response.status_code = 200

    return {"event_id": event.event_id, "status": result, "review_status": "pending_review"}


@router.get("/webhooks/accounts/pending")
def pending_accounts_events(limit: int = Query(default=50, ge=1, le=200)):
    events = database.get_accounts_events(limit)
    return {"count": len(events), "results": events}
