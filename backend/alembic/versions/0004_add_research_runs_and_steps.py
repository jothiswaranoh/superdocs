"""Add research_runs and research_run_steps tables

Revision ID: 0004
Revises: 0003
Create Date: 2026-08-15 02:00:00.000000

This migration:
1. Creates 'research_runs' table.
2. Creates 'research_run_steps' table with foreign key to research_runs.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0004'
down_revision: Union[str, None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create research_runs table
    op.create_table(
        'research_runs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('question', sa.Text(), nullable=False),
        sa.Column('status', sa.String(), nullable=False, server_default='pending'),
        sa.Column('current_step', sa.String(), nullable=False, server_default='pending'),
        sa.Column('result', JSONB(), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('prompt_tokens', sa.Integer(), server_default='0'),
        sa.Column('completion_tokens', sa.Integer(), server_default='0'),
        sa.Column('total_tokens', sa.Integer(), server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_research_runs_id'), 'research_runs', ['id'], unique=False)
    op.create_index(op.f('ix_research_runs_status'), 'research_runs', ['status'], unique=False)

    # 2. Create research_run_steps table
    op.create_table(
        'research_run_steps',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('run_id', sa.String(), nullable=False),
        sa.Column('step_name', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False, server_default='pending'),
        sa.Column('input_summary', sa.Text(), nullable=True),
        sa.Column('output_summary', sa.Text(), nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata', JSONB(), nullable=True),
        sa.ForeignKeyConstraint(['run_id'], ['research_runs.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_research_run_steps_id'), 'research_run_steps', ['id'], unique=False)
    op.create_index(op.f('ix_research_run_steps_run_id'), 'research_run_steps', ['run_id'], unique=False)
    op.create_index(op.f('ix_research_run_steps_step_name'), 'research_run_steps', ['step_name'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_research_run_steps_step_name'), table_name='research_run_steps')
    op.drop_index(op.f('ix_research_run_steps_run_id'), table_name='research_run_steps')
    op.drop_index(op.f('ix_research_run_steps_id'), table_name='research_run_steps')
    op.drop_table('research_run_steps')

    op.drop_index(op.f('ix_research_runs_status'), table_name='research_runs')
    op.drop_index(op.f('ix_research_runs_id'), table_name='research_runs')
    op.drop_table('research_runs')
