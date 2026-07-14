# AI Agent CRM Integration Prototype

A fully local CRM workflow that demonstrates how a rules-based agent can interact with structured customer data through controlled FastAPI endpoints, with each action recorded in an audit trail.

The project uses only free, open-source tools. It does not require paid APIs, LLM APIs, cloud services, API keys, or external datasets.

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
│   └── main_api.py
├── .gitignore
├── README.md
└── requirements.txt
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

The generator uses a fixed random seed, so the same customer records are produced each time. Running it recreates the database and clears existing audit logs.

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

## Limitations

- intent detection is based on defined keywords and patterns
- the CRM data is synthetic and limited to 40 records
- there is no authentication or role-based access control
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