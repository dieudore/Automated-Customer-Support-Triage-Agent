# Automated-Customer-Support-Triage-Agent
Developed a backend microservice to classify incoming user inquiries by intent, language, and urgency, routing them to appropriate support workflows and storing ticket records. Achieved consistent categorization across 50+ simulated test cases and documented API endpoints using Swagger/FastAPI.

A backend microservice built with **Python**, **FastAPI**, and **MySQL** that automatically classifies incoming customer support inquiries by **intent**, **language**, and **urgency**, routes them to the appropriate support workflows, and persists ticket records for lifecycle tracking and historical querying.

---

## Key Features

- **Multi-Label Inquiry Classification:** Analyzes incoming messages to extract structured metadata (`intent`, `language`, and `urgency`) in a single pass.
- **Deterministic JSON Schema Enforcement:** Uses structured system prompts and strict JSON schema validation to guarantee reliable, parseable outputs prior to database insertion.
- **Automated Workflow Routing:** Dynamically assigns tickets to specialized support queues based on classified intent and priority levels.
- **Relational Ticket Persistence:** Integrates with MySQL to handle automated ticket creation, status updates, and historical querying.
- **Interactive API Documentation:** Auto-generated OpenAPI/Swagger UI for testing and exploring endpoints out of the box.
- **Verified Evaluation Suite:** Tested across 50+ simulated scenarios covering edge cases, ambiguous requests, and multilingual inputs.

---

## Tech Stack

- **Language:** Python 3.10+
- **Framework:** FastAPI & Uvicorn
- **Database:** MySQL
- **LLM & Prompting:** Structured System Prompts, Strict JSON Schema Outputs
- **Documentation:** Swagger UI / OpenAPI

---

## Project Structure

```text
automated-support-triage-agent/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── routes/              # Ticket ingestion, status, and query endpoints
│   ├── services/            # LLM triage logic and workflow routing
│   ├── schemas/             # Pydantic & JSON validation schemas
│   └── database/            # MySQL connection and ORM/query models
├── tests/
│   └── test_triage.py       # 50+ simulated test cases for classification & routing
├── .env.example             # Environment variable template
├── requirements.txt         # Project dependencies
└── README.md

## Getting Started

```text
Prerequisites
Python 3.10 or higher

A running MySQL instance

An API key for your configured LLM provider

Installation
1  Clone the repository:

git clone [https://github.com/yourusername/automated-support-triage-agent.git](https://github.com/yourusername/automated-support-triage-agent.git)
cd automated-support-triage-agent

2  Create and activate a virtual environment:

python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

3  Install dependencies:

pip install -r requirements.txt

4  Configure environment variables:
Copy .env.example to .env and update the credentials:

DATABASE_URL=mysql+pymysql://user:password@localhost:3306/support_triage
LLM_API_KEY=your_api_key_here

5  Run the application:

uvicorn app.main:app --reload

API Usage & Documentation
Once the server is running, access the interactive Swagger documentation at:

Swagger UI: http://127.0.0.1:8000/docs

ReDoc: http://127.0.0.1:8000/redoc

Example Request: Triage & Create Ticket
POST /tickets/triage

{
  "customer_id": "cust_94821",
  "message": "My payment failed twice this morning and I need access to my account before our client demo in an hour!"
}

Example Response

{
  "ticket_id": 1042,
  "status": "open",
  "classification": {
    "intent": "billing_and_payment",
    "language": "en",
    "urgency": "high"
  },
  "routed_workflow": "tier_2_billing_escalation",
  "created_at": "2026-12-10T19:15:00Z"
}

Core Endpoints
Method	      Endpoint	                      Description
POST	        /tickets/triage	                Classifies an inquiry, routes it, and creates a MySQL record
GET	          /tickets/{ticket_id}	          Retrieves details and current status of a specific ticket
PATCH	        /tickets/{ticket_id}/status	    Updates the workflow status of an existing ticket
GET	          /tickets	                      Queries historical tickets filtered by intent, urgency, or status

Testing
Run the simulated evaluation suite to verify schema compliance and routing consistency across all 50+ test cases:

pytest tests/
