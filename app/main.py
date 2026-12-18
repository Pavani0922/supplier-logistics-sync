
from fastapi import FastAPI

from app.api.webhooks import router as webhook_router
from app.db.database import engine, Base
from app.models.webhook_event import WebhookEvent

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Supplier Logistics Sync Service",
    description="Multi Tenant Supplier & Logistics Webhook Sync Service",
    version="1.0.0"
)

app.include_router(webhook_router)


@app.get("/")
def home():
    return {"message": "Supplier Logistics Sync Service is running!"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
