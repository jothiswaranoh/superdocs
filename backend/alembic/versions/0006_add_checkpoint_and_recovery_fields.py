"""Add checkpoint and recovery fields to research_runs table

Revision ID: 0006
Revises: 0005
Create Date: 2026-08-15 04:25:00.000000

This migration:
1. Adds workflow_state, completed_steps, last_checkpoint_at, recovery_count, and locked_at columns to research_runs.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0006'
down_revision: Union[str, None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('research_runs', sa.Column('workflow_state', JSONB(), nullable=True))
    op.add_column('research_runs', sa.Column('completed_steps', JSONB(), nullable=True))
    op.add_column('research_runs', sa.Column('last_checkpoint_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('research_runs', sa.Column('recovery_count', sa.Integer(), server_default='0'))
    op.add_column('research_runs', sa.Column('locked_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('research_runs', 'locked_at')
    op.drop_column('research_runs', 'recovery_count')
    op.drop_column('research_runs', 'last_checkpoint_at')
    op.drop_column('research_runs', 'completed_steps')
    op.drop_column('research_runs', 'workflow_state')
