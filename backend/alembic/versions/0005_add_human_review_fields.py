"""Add human review fields to research_runs table

Revision ID: 0005
Revises: 0004
Create Date: 2026-08-15 04:00:00.000000

This migration:
1. Adds proposed_result, review_status, review_decisions, reviewed_at, reviewer_notes columns to research_runs.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0005'
down_revision: Union[str, None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('research_runs', sa.Column('proposed_result', JSONB(), nullable=True))
    op.add_column('research_runs', sa.Column('review_status', sa.String(), nullable=False, server_default='pending'))
    op.add_column('research_runs', sa.Column('review_decisions', JSONB(), nullable=True))
    op.add_column('research_runs', sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('research_runs', sa.Column('reviewer_notes', sa.Text(), nullable=True))
    op.create_index(op.f('ix_research_runs_review_status'), 'research_runs', ['review_status'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_research_runs_review_status'), table_name='research_runs')
    op.drop_column('research_runs', 'reviewer_notes')
    op.drop_column('research_runs', 'reviewed_at')
    op.drop_column('research_runs', 'review_decisions')
    op.drop_column('research_runs', 'review_status')
    op.drop_column('research_runs', 'proposed_result')
