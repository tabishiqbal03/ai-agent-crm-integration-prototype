"""Simulate an accounts system delivering a signed event to the local CRM."""

import argparse
import hashlib
import hmac
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event-id", default="demo-invoice-001")
    args = parser.parse_args()
    secret = os.environ.get("CRM_WEBHOOK_SECRET")
    if not secret:
        parser.error("Set CRM_WEBHOOK_SECRET first, using the same secret as the API.")

    event = {
        "event_id": args.event_id,
        "event_type": "invoice.overdue",
        "customer_id": "CUST001",
        "invoice_id": "INV-001",
        "amount_minor": 12500,
        "currency": "EUR",
    }
    body = json.dumps(event).encode()
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    request = Request(
        "http://127.0.0.1:8000/webhooks/accounts",
        data=body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": signature},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            print(response.status, response.read().decode())
    except HTTPError as exc:
        print(exc.code, exc.read().decode())
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
