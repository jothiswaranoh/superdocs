"""Add mcp_audit_logs table

Revision ID: 0007
Revises: 0006
Create Date: 2026-08-15 04:40:00.000000

This migration:
1. Creates mcp_audit_logs table for machine operation audit trailing.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0007'
down_revision: Union[str, None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mcp_audit_logs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('run_id', sa.String(), nullable=True),
        sa.Column('tool_name', sa.String(), nullable=False),
        sa.Column('actor', sa.String(), nullable=False, server_default='machine'),
        sa.Column('input_summary', sa.Text(), nullable=True),
        sa.Column('output_summary', sa.Text(), nullable=True),
        sa.Column('status', sa.String(), nullable=False, server_default='success'),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('metadata', JSONB(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mcp_audit_logs_id'), 'mcp_audit_logs', ['id'], unique=False)
    op.create_index(op.f('ix_mcp_audit_logs_run_id'), 'mcp_audit_logs', ['run_id'], unique=False)
    op.create_index(op.f('ix_mcp_audit_logs_tool_name'), 'mcp_audit_logs', ['tool_name'], unique=False)
    op.create_index(op.f('ix_mcp_audit_logs_actor'), 'mcp_audit_logs', ['actor'], unique=False)
    op.create_index(op.f('ix_mcp_audit_logs_timestamp'), 'mcp_audit_logs', ['timestamp'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_mcp_audit_logs_timestamp'), table_name='mcp_audit_logs')
    op.drop_index(op.f('ix_mcp_audit_logs_actor'), table_name='mcp_audit_logs')
    op.drop_index(op.f('ix_mcp_audit_logs_tool_name'), table_name='mcp_audit_logs')
    op.drop_index(op.f('ix_mcp_audit_logs_run_id'), table_name='mcp_audit_logs')
    op.drop_index(op.f('ix_mcp_audit_logs_id'), table_name='mcp_audit_logs')
    op.drop_table('mcp_audit_logs')
