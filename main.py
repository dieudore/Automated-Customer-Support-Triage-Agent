import os
from typing import Literal, Optional, List
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field
from openai import OpenAI
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
load_dotenv()
app = FastAPI(
    title="Automated Customer Support Triage Agent",
    description="Classifies customer inquiries by intent, language, and urgency, routes them to support queues, and persists records in MySQL.",
    version="1.0.0",
)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
# print(api_key)
# --- 1. Pydantic Models & Strict LLM Output Schema ---
class TriageClassification(BaseModel):
    intent: Literal[
        "billing_refund",
        "technical_bug",
        "account_access",
        "feature_request",
        "general_inquiry",
    ] = Field(..., description="Primary category of the customer inquiry.")
    language: str = Field(
        ..., description="ISO 639-1 two-letter language code (e.g., 'en', 'fr', 'es')."
    )
    urgency: Literal["low", "medium", "high", "critical"] = Field(
        ..., description="Urgency level based on business impact and customer sentiment."
    )
    summary: str = Field(
        ..., description="Concise one-sentence summary of the issue in English."
    )
class TicketCreateRequest(BaseModel):
    customer_email: EmailStr
    inquiry_text: str = Field(..., min_length=5, max_length=5000)
class TicketStatusUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved"]
class TicketResponse(BaseModel):
    id: int
    customer_email: str
    inquiry_text: str
    intent: str
    language: str
    urgency: str
    assigned_queue: str
    summary: str
    status: str
# --- 2. Database Connection Helper ---
def get_db_connection():
    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "support_triage"),
        )
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database connection error: {str(e)}")
# --- 3. Routing Logic & LLM Triage Engine ---
QUEUE_ROUTING_MAP = {
    "billing_refund": "finance_billing_queue",
    "technical_bug": "tier2_engineering_queue",
    "account_access": "security_identity_queue",
    "feature_request": "product_feedback_queue",
    "general_inquiry": "tier1_general_support",
}

def determine_queue(intent: str, urgency: str) -> str:
    if urgency == "critical":
        return "escalation_incident_response"
    return QUEUE_ROUTING_MAP.get(intent, "tier1_general_support")
SYSTEM_PROMPT = """
You are an expert Customer Support Triage Agent. Analyze the incoming customer message and extract:
1. intent: Classify into billing_refund, technical_bug, account_access, feature_request, or general_inquiry.
2. language: Detect the ISO 639-1 two-letter language code (e.g., 'en', 'fr').
3. urgency:
   - 'critical': System outage, security breach, payment failure blocking active operations.
   - 'high': Broken core feature, locked account, frustrated customer needing fast resolution.
   - 'medium': Standard bug with workaround, routine billing question.
   - 'low': General question, feature suggestion, non-urgent feedback.
4. summary: Write a clear, 1-sentence summary in English regardless of the input language.
"""

def classify_inquiry(inquiry_text: str) -> TriageClassification:
    try:
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": inquiry_text},
            ],
            response_format=TriageClassification,
            temperature=0.0,
        )
        return completion.choices[0].message.parsed
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM classification failed: {str(e)}")

# --- 4. API Endpoints ---

@app.post("/tickets/triage", response_model=TicketResponse, status_code=201)
def create_and_triage_ticket(payload: TicketCreateRequest):
    """Classifies an incoming inquiry, determines the support queue, and stores the ticket in MySQL."""
    classification = classify_inquiry(payload.inquiry_text)
    assigned_queue = determine_queue(classification.intent, classification.urgency)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        insert_query = """
            INSERT INTO tickets 
            (customer_email, inquiry_text, intent, language, urgency, assigned_queue, summary, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'open')
        """
        values = (
            payload.customer_email,
            payload.inquiry_text,
            classification.intent,
            classification.language,
            classification.urgency,
            assigned_queue,
            classification.summary,
        )
        cursor.execute(insert_query, values)
        conn.commit()
        ticket_id = cursor.lastrowid

        cursor.execute("SELECT * FROM tickets WHERE id = %s", (ticket_id,))
        created_ticket = cursor.fetchone()
        return created_ticket
    finally:
        cursor.close()
        conn.close()

@app.get("/tickets", response_model=List[TicketResponse])
def query_tickets(
    status: Optional[Literal["open", "in_progress", "resolved"]] = Query(None),
    urgency: Optional[Literal["low", "medium", "high", "critical"]] = Query(None),
    assigned_queue: Optional[str] = Query(None),
):
    """Retrieves historical tickets with optional filtering by status, urgency, or queue."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = "SELECT * FROM tickets WHERE 1=1"
        params = []

        if status:
            query += " AND status = %s"
            params.append(status)
        if urgency:
            query += " AND urgency = %s"
            params.append(urgency)
        if assigned_queue:
            query += " AND assigned_queue = %s"
            params.append(assigned_queue)

        query += " ORDER BY created_at DESC LIMIT 100"
        cursor.execute(query, tuple(params))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

@app.patch("/tickets/{ticket_id}/status", response_model=TicketResponse)
def update_ticket_status(ticket_id: int, payload: TicketStatusUpdate):
    """Updates the lifecycle status of an existing support ticket."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("UPDATE tickets SET status = %s WHERE id = %s", (payload.status, ticket_id))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Ticket not found")

        cursor.execute("SELECT * FROM tickets WHERE id = %s", (ticket_id,))
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()