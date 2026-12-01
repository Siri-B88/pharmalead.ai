from next_best_actions import router as nba_router
from management_copilot import router as management_copilot_router
from sales_copilot import router as sales_copilot_router
from ai_context import router as ai_context_router
from opportunity_risks import router as risk_router
from followups import router as followup_router
from opportunities import router as opportunity_router
from lead_lifecycle import router as lifecycle_router
from crm import router as crm_router
from notifications import router as notification_router
from assignment import router as assignment_router
from qualification import router as qualification_router
from bulk_capture import router as bulk_router
from website_capture import router as website_router
from leads import router as lead_router
from dashboards import router as dashboard_router
from auth import router as auth_router
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from database import engine
from representatives import router as representative_router
from sales_analytics import router as analytics_router
from ai_service import router as ai_router

app = FastAPI(
    title="PharmaLead AI",
    description="AI-powered pharmaceutical lead management platform",
    version="0.1.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(representative_router)
app.include_router(lead_router)
app.include_router(website_router)
app.include_router(bulk_router)
app.include_router(qualification_router)
app.include_router(assignment_router)
app.include_router(notification_router)
app.include_router(crm_router)
app.include_router(lifecycle_router)
app.include_router(opportunity_router)
app.include_router(followup_router)
app.include_router(analytics_router)
app.include_router(ai_router)
app.include_router(ai_context_router)
app.include_router(sales_copilot_router)
app.include_router(management_copilot_router)
app.include_router(nba_router)
@app.get("/")
def home():
    return {
        "project": "PharmaLead AI",
        "message": "Backend is running successfully",
        "version": "0.1.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "backend": "running"
    }


@app.get("/health/db")
def database_health():

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "connected",
            "database": "pharmalead_ai"
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )