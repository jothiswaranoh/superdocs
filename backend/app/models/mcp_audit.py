import uuid
from sqlalchemy import Column, String, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.core.database import Base


def generate_audit_id():
    return f"mcp-audit-{uuid.uuid4().hex[:12]}"


class MCPAuditLog(Base):
    """
    Persistent audit log table for Model Context Protocol (MCP) tool calls and machine operations.
    """
    __tablename__ = "mcp_audit_logs"

    id = Column(String, primary_key=True, index=True, default=generate_audit_id)
    run_id = Column(String, nullable=True, index=True)
    tool_name = Column(String, nullable=False, index=True)
    actor = Column(String, nullable=False, default="machine", index=True)
    input_summary = Column(Text, nullable=True)
    output_summary = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="success")
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    metadata_ = Column("metadata", JSONB, nullable=True)
