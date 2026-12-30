"""API integration tests using an isolated synthetic SQLite database."""

import hashlib
import hmac
import json
import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from src import database, generate_data
from src.main_api import app

SECRET = "local-test-secret"
EVENT = {
    "event_id": "evt-001",
    "event_type": "invoice.overdue",
    "customer_id": "CUST001",
    "invoice_id": "INV-001",
    "amount_minor": 12500,
    "currency": "EUR",
}


class AccountsWebhookTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.db = Path(folder) / "crm.db"
        self.enterContext(patch.object(database, "DB_PATH", self.db))
        self.enterContext(patch.object(generate_data, "DB_PATH", self.db))
        self.enterContext(patch.dict(os.environ, {"CRM_WEBHOOK_SECRET": SECRET}))
        generate_data.create_database()
        self.client = self.enterContext(TestClient(app))

    def deliver(self, event=None, *, body=None, signature=None, content_type="application/json"):
        if body is None:
            body = json.dumps(EVENT if event is None else event).encode()
        if signature is None:
            signature = "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
        headers = {"Content-Type": content_type}
        if signature:
            headers["X-Webhook-Signature"] = signature
        return self.client.post("/webhooks/accounts", content=body, headers=headers)

    def pending(self):
        return self.client.get("/webhooks/accounts/pending").json()["results"]

    def logs(self):
        return self.client.get("/audit-logs").json()["results"]

    def test_valid_event_is_queued_without_changing_customer(self):
        before = self.client.get("/customers/CUST001").json()
        response = self.deliver()
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["review_status"], "pending_review")
        self.assertEqual(self.pending()[0]["event_id"], EVENT["event_id"])
        self.assertEqual(self.pending()[0]["amount_minor"], 12500)
        self.assertEqual(self.logs()[0]["result_status"], "pending_review")
        self.assertEqual(self.client.get("/customers/CUST001").json(), before)

    def test_identical_retry_is_idempotent(self):
        self.assertEqual(self.deliver().status_code, 202)
        self.assertEqual(self.deliver().status_code, 200)
        self.assertEqual(len(self.pending()), 1)
        self.assertEqual(len(self.logs()), 1)

    def test_same_event_id_with_different_amount_is_rejected(self):
        self.deliver()
        self.assertEqual(self.deliver({**EVENT, "amount_minor": 500}).status_code, 409)
        self.assertEqual(self.pending()[0]["amount_minor"], 12500)
        self.assertEqual(len(self.logs()), 1)

    def test_concurrent_retries_create_one_event(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            responses = list(pool.map(lambda _: self.deliver().status_code, range(4)))
        self.assertEqual(sorted(responses), [200, 200, 200, 202])
        self.assertEqual(len(self.pending()), 1)
        self.assertEqual(len(self.logs()), 1)

    def test_missing_signature_rejected(self):
        self.assertEqual(self.deliver(signature="").status_code, 401)
        self.assertEqual(self.pending(), [])
        self.assertEqual(self.logs(), [])

    def test_invalid_signature_rejected(self):
        self.assertEqual(self.deliver(signature="sha256=incorrect").status_code, 401)
        self.assertEqual(self.pending(), [])

    def test_missing_secret_disables_webhook(self):
        with patch.dict(os.environ, {"CRM_WEBHOOK_SECRET": ""}):
            self.assertEqual(self.deliver().status_code, 503)

    def test_unknown_customer_rejected(self):
        self.assertEqual(self.deliver({**EVENT, "customer_id": "CUST999"}).status_code, 404)
        self.assertEqual(self.pending(), [])
        self.assertEqual(self.logs(), [])

    def test_invalid_payloads_rejected(self):
        for change in (
            {"event_type": "invoice.paid"},
            {"amount_minor": -1},
            {"amount_minor": "12500"},
            {"currency": "INVALID"},
            {"unexpected": "extra field"},
        ):
            with self.subTest(change=change):
                self.assertEqual(self.deliver({**EVENT, **change}).status_code, 422)
        self.assertEqual(self.deliver(body=b"{").status_code, 422)
        self.assertEqual(self.pending(), [])
        self.assertEqual(self.logs(), [])

    def test_oversized_payload_rejected(self):
        self.assertEqual(self.deliver(body=b"x" * 8193).status_code, 413)

    def test_wrong_content_type_rejected(self):
        self.assertEqual(self.deliver(content_type="text/plain").status_code, 415)

    def test_audit_failure_rolls_back_event(self):
        with sqlite3.connect(self.db) as connection:
            connection.execute("DROP TABLE audit_logs")
        with TestClient(app, raise_server_exceptions=False) as client:
            original = self.client
            self.client = client
            try:
                self.assertEqual(self.deliver().status_code, 500)
            finally:
                self.client = original
        self.assertEqual(self.pending(), [])

    def test_data_generation_clears_queue_and_audit(self):
        self.deliver()
        generate_data.create_database()
        self.assertEqual(self.pending(), [])
        self.assertEqual(self.logs(), [])

    def test_existing_crm_endpoints_still_work(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        self.assertEqual(self.client.get("/customers/search", params={"query": "CUST001"}).json()["count"], 1)
        self.assertEqual(self.client.get("/customers/CUST001/summary").status_code, 200)
        self.assertEqual(self.client.get("/customers/overdue").status_code, 200)
        response = self.client.post("/audit-logs", json={
            "user_request": "show CUST001", "detected_intent": "lookup",
            "selected_tool": "get_customer", "result_status": "success",
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(self.logs()), 1)

    def test_pending_limit_validated(self):
        self.assertEqual(self.client.get("/webhooks/accounts/pending?limit=0").status_code, 422)


if __name__ == "__main__":
    unittest.main()
