"""Add research_run_id and research_run_ids to fat_projects

Revision ID: 0011
Revises: 0010
Create Date: 2026-08-16 09:36:00.000000

This migration:
1. Adds research_run_id column to fat_projects table.
2. Adds research_run_ids JSONB column to fat_projects table.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0011'
down_revision: Union[str, None] = '0010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("ALTER TABLE fat_projects ADD COLUMN IF NOT EXISTS research_run_id VARCHAR REFERENCES research_runs(id) ON DELETE SET NULL;"))
    conn.execute(sa.text("ALTER TABLE fat_projects ADD COLUMN IF NOT EXISTS research_run_ids JSONB DEFAULT '[]'::jsonb;"))


def downgrade() -> None:
    op.drop_column('fat_projects', 'research_run_ids')
    op.drop_column('fat_projects', 'research_run_id')
