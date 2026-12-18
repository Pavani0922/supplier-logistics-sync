
from sqlalchemy import (
    Column,
    Integer,
    String,
    JSON,
    DateTime,
    UniqueConstraint,
    Text
)
from sqlalchemy.sql import func

from app.db.database import Base


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "event_id",
            name="uq_tenant_event"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, index=True, nullable=False)
    event_id = Column(String, index=True, nullable=False)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    status = Column(String, default="received")
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class DeadLetterEvent(Base):
    __tablename__ = "dead_letter_events"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, nullable=False)
    event_id = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    error_message = Column(Text, nullable=False)
    retry_count = Column(Integer, default=0)
    status = Column(String, default="pending")
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
