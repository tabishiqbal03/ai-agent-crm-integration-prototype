# AI Agent CRM Integration Prototype

A fully local CRM workflow that demonstrates how a rules-based agent can interact with structured customer data through controlled FastAPI endpoints, with each action recorded in an audit trail.

The project uses only free, open-source tools. It does not require paid APIs, LLM APIs, cloud services, API keys, or external datasets. The optional accounts webhook uses a locally configured shared secret.

---

## Project Overview

The application accepts plain-English CRM requests, detects the user's intent using transparent rules, selects an approved API tool, calls the FastAPI backend, and records the outcome.

Example workflow:

```text
User request
    ↓
Rules-based intent detection
    ↓
Approved tool selection
    ↓
API client
    ↓
FastAPI endpoint
    ↓
SQLite database
    ↓
Audit record
```

The agent does not query SQLite directly. Customer access and audit logging are handled through controlled API endpoints.

---

## Technologies

| Area | Tools |
|---|---|
| Programming | Python |
| API | FastAPI, Uvicorn |
| Database | SQLite |
| Dashboard | Streamlit |
| Data handling | pandas |
| HTTP client | requests |
| Validation | Pydantic |
| Data source | Locally generated synthetic CRM records |

**Recommended Python version:** Python 3.12

---

## Features

- locally generated synthetic CRM data
- reproducible dataset generation using a fixed random seed
- controlled REST API access to customer records
- rules-based intent detection
- approved tool selection
- customer lookup by ID
- customer search by name or ID
- overdue-customer review
- plain-English customer summaries
- API health checks
- API-based audit logging
- signed accounts webhook for overdue-invoice events, with a pending-review queue and duplicate protection
- recent audit-log retrieval
- Streamlit dashboard with separate workflow, overdue-customer, and audit views
- FastAPI Swagger documentation
- relative project paths with no machine-specific configuration

---
---

## Screenshots

### Agent Workflow

![Agent Workflow](screenshots/agent_workflow.png)

### Overdue Customer Review

![Overdue Customers](screenshots/overdue_customers.png)

### Audit Trail

![Audit Logs](screenshots/audit_logs.png)

### FastAPI Documentation

![FastAPI Documentation](screenshots/fastapi_docs.png)

## Project Structure

```text
ai-agent-crm-integration-prototype/
├── app/
│   └── streamlit_app.py
├── data/
│   └── .gitkeep
├── logs/
│   └── .gitkeep
├── src/
│   ├── __init__.py
│   ├── agent.py
│   ├── api_client.py
│   ├── database.py
│   ├── generate_data.py
│   ├── main_api.py
│   ├── send_demo_webhook.py
│   └── webhooks.py
├── tests/
│   └── test_accounts_webhook.py
├── .gitignore
├── README.md
├── requirements.txt
└── requirements-dev.txt
```

The generated SQLite database is saved locally at:

```text
data/crm_database.db
```

It is excluded from Git and can be recreated at any time.

---

## Architecture

```text
Streamlit dashboard
        ↓
Rules-based agent
        ↓
API client
        ↓
FastAPI
        ↓
Database helper layer
        ↓
SQLite
```

The agent can only use functions exposed through `api_client.py`. These functions call defined FastAPI endpoints rather than allowing arbitrary database access.

Audit records contain:

- timestamp
- original user request
- detected intent
- selected tool
- result status
- short result details

---

## Rules-Based Agent

The agent uses keyword matching and regular expressions rather than a language model.

Supported intents include:

| Intent | Example request | Selected tool |
|---|---|---|
| List overdue customers | `show overdue customers` | `get_overdue_customers` |
| Summarise a customer | `summarise customer CUST001` | `get_customer_summary` |
| Search customers | `find customer Sarah` | `search_customers` |
| Retrieve a customer | `show CUST001` | `get_customer` |
| Check API health | `check API health` | `health_check` |
| View audit logs | `show audit logs` | `get_audit_logs` |

Requests that do not match an approved rule return a controlled response rather than running arbitrary commands.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check whether the API is running |
| GET | `/customers/search?query=...` | Search customers by name or ID |
| GET | `/customers/overdue` | Return customers marked as overdue |
| GET | `/customers/{customer_id}` | Return one customer record |
| GET | `/customers/{customer_id}/summary` | Return a plain-English customer summary |
| POST | `/audit-logs` | Create an audit record |
| GET | `/audit-logs?limit=50` | Return recent audit records |
| POST | `/webhooks/accounts` | Receive a signed overdue-invoice event and queue it for review |
| GET | `/webhooks/accounts/pending` | List queued events for manual review |

Interactive API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

---

## Synthetic CRM Data

Running the generator creates 40 fictional customer records with fields including:

- customer ID
- name and email
- plan type
- account status
- monthly spend
- outstanding balance
- overdue flag
- support-ticket count
- rules-derived risk level
- CRM note

No real customer information or external dataset is used.

The generator uses a fixed random seed, so the same customer records are produced each time. Running it recreates the database and clears existing audit logs and pending accounts events.

---

## Setup

### 1. Open the project folder

```cmd
cd /d "C:\Users\tabis\ai-agent-crm-integration-prototype"
```

For another machine, navigate to the folder where the repository was cloned or extracted.

### 2. Create a Python 3.12 virtual environment

```cmd
py -3.12 -m venv .venv
```

### 3. Activate the environment

```cmd
.venv\Scripts\activate
```

### 4. Install dependencies

```cmd
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Generate the SQLite database

```cmd
python src\generate_data.py
```

Expected result:

```text
Created 40 synthetic customers in ...\data\crm_database.db
```

---

## Run the Application

The FastAPI backend and Streamlit dashboard must run in separate terminals.

### Terminal 1: FastAPI

```cmd
.venv\Scripts\activate
uvicorn src.main_api:app --reload
```

FastAPI runs at:

```text
http://127.0.0.1:8000
```

### Terminal 2: Streamlit

```cmd
.venv\Scripts\activate
streamlit run app\streamlit_app.py
```

Streamlit normally opens at:

```text
http://localhost:8501
```

---

## Testing the Workflow

Try these requests in the Streamlit dashboard:

```text
show overdue customers
summarise customer CUST001
find customer Sarah
show CUST001
check API health
show audit logs
```

A successful request displays:

- detected intent
- selected tool
- workflow status
- audit status
- API result

You can also verify the API directly:

```text
http://127.0.0.1:8000/health
http://127.0.0.1:8000/customers/CUST001
http://127.0.0.1:8000/customers/CUST001/summary
http://127.0.0.1:8000/customers/overdue
http://127.0.0.1:8000/audit-logs
```

---

## Accounts webhook integration

The webhook demonstrates a system-to-system workflow rather than a live ERP connection. A simulated accounts service notifies the CRM when an invoice becomes overdue. Unlike the CRM agent's REST lookups, the sender pushes an event to the CRM without the CRM polling it.

### Flow

```text
Simulated accounts service
        ↓ signed POST /webhooks/accounts
Verify HMAC-SHA256 signature and validate event schema
        ↓
Check customer ID and detect duplicate event IDs
        ↓
SQLite pending-review event + audit record (one transaction)
        ↓
Accounts team reviews the event; no automatic balance changes
```

The receiver accepts only `invoice.overdue` events. A valid event contains an event ID, customer ID, invoice ID, integer amount in minor currency units (e.g. 12500 = EUR 125.00), and currency (EUR, GBP or USD).

The HMAC signature is calculated over the exact JSON bytes using a shared secret. A valid signature verifies that the sender knows the secret and that the body was not altered. Repeated deliveries with the same event ID and fields return HTTP 200 without inserting another event or audit record; a reused ID with different fields returns 409. Invalid payloads, signatures and unknown customers are rejected.

### Try it locally

Install the normal dependencies and generate the demo database using the setup instructions above. Set a local-only shared secret in **both** terminals before starting the API or sending an event (use your own value, never commit a real secret):

Windows CMD:

```cmd
set CRM_WEBHOOK_SECRET=local-demo-only-change-me
```

macOS/Linux:

```bash
export CRM_WEBHOOK_SECRET=local-demo-only-change-me
```

In terminal 1, start the API on localhost:

```bash
uvicorn src.main_api:app --reload
```

In terminal 2, send the simulated event:

```bash
python -m src.send_demo_webhook
```

Expected first response: HTTP 202, `{"event_id":"demo-invoice-001","status":"queued","review_status":"pending_review"}`. Repeat the same command to see HTTP 200 with status `duplicate`. Use `--event-id demo-invoice-002` for another example.

View the pending queue at [http://127.0.0.1:8000/webhooks/accounts/pending](http://127.0.0.1:8000/webhooks/accounts/pending) and the existing audit trail at [http://127.0.0.1:8000/audit-logs](http://127.0.0.1:8000/audit-logs). The event also appears in the dashboard's audit view.

### Manual review procedure

1. Open the pending queue and check the event ID, customer ID, invoice ID, amount and currency.
2. Retrieve the customer through the existing CRM endpoint.
3. Compare the notification against the original invoice in the accounts system before taking any action. The demo has no authoritative invoice ledger, so it cannot perform that check itself.
4. Resolve discrepancies with the accounts team. Do not use the notification alone to update balances or contact customers.

The prototype intentionally stops at a review queue. It does not implement approval, resolution or automatic account updates.

### Automated checks

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

The 15 integration tests cover accepted events, validation, missing and invalid signatures, unknown customers, duplicate and concurrent retries, conflicting duplicates, request size limits, rollback on audit failure, queue reset, and existing CRM API behaviour. They use a temporary synthetic database and do not call external services.

---

## Limitations

- intent detection is based on defined keywords and patterns
- the CRM data is synthetic and limited to 40 records
- the webhook sender uses shared-secret HMAC verification; the remaining local endpoints have no authentication or role-based access control
- the webhook is a simulated accounting integration, not an actual ERP; no TLS, timestamp-based replay window, or production monitoring is provided
- run on localhost only with synthetic data; do not expose the demo to the internet
- the application is designed for local demonstration rather than production use
- risk levels are generated using simple business rules
- audit details are stored as shortened text rather than structured JSON

---

## Data and Privacy

All customer records are fictional and generated locally.

The project does not use:

- real customer data
- external datasets
- paid APIs
- language-model APIs
- cloud databases
- external authentication services
- API keys
