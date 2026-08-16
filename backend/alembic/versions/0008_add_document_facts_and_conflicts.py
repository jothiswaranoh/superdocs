"""Add document_facts, document_conflicts, and conflict_facts tables

Revision ID: 0008
Revises: 0007
Create Date: 2026-08-15 04:45:00.000000

This migration:
1. Creates document_facts table for structured fact storage with provenance.
2. Creates document_conflicts table for tracking contradiction review status.
3. Creates conflict_facts junction table connecting conflicts to facts.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0008'
down_revision: Union[str, None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. document_facts
    op.create_table(
        'document_facts',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('document_id', sa.String(), nullable=False),
        sa.Column('chunk_id', sa.String(), nullable=False),
        sa.Column('document_name', sa.String(), nullable=False),
        sa.Column('subject', sa.String(), nullable=False),
        sa.Column('attribute', sa.String(), nullable=False),
        sa.Column('value', sa.Text(), nullable=False),
        sa.Column('normalized_value', sa.Float(), nullable=True),
        sa.Column('unit', sa.String(), nullable=True),
        sa.Column('fact_type', sa.String(), nullable=False, server_default='general'),
        sa.Column('confidence', sa.Float(), server_default='1.0'),
        sa.Column('source_text', sa.Text(), nullable=True),
        sa.Column('page_number', sa.Integer(), nullable=True),
        sa.Column('section', sa.String(), nullable=True),
        sa.Column('metadata', JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_document_facts_id'), 'document_facts', ['id'], unique=False)
    op.create_index(op.f('ix_document_facts_document_id'), 'document_facts', ['document_id'], unique=False)
    op.create_index(op.f('ix_document_facts_chunk_id'), 'document_facts', ['chunk_id'], unique=False)
    op.create_index(op.f('ix_document_facts_subject'), 'document_facts', ['subject'], unique=False)
    op.create_index(op.f('ix_document_facts_attribute'), 'document_facts', ['attribute'], unique=False)
    op.create_index(op.f('ix_document_facts_fact_type'), 'document_facts', ['fact_type'], unique=False)

    # 2. document_conflicts
    op.create_table(
        'document_conflicts',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('subject', sa.String(), nullable=False),
        sa.Column('attribute', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False, server_default='open'),
        sa.Column('severity', sa.String(), nullable=False, server_default='high'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('accepted_fact_id', sa.String(), nullable=True),
        sa.Column('reviewer', sa.String(), nullable=True),
        sa.Column('reviewer_notes', sa.Text(), nullable=True),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['accepted_fact_id'], ['document_facts.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_document_conflicts_id'), 'document_conflicts', ['id'], unique=False)
    op.create_index(op.f('ix_document_conflicts_subject'), 'document_conflicts', ['subject'], unique=False)
    op.create_index(op.f('ix_document_conflicts_attribute'), 'document_conflicts', ['attribute'], unique=False)
    op.create_index(op.f('ix_document_conflicts_status'), 'document_conflicts', ['status'], unique=False)

    # 3. conflict_facts junction table
    op.create_table(
        'conflict_facts',
        sa.Column('conflict_id', sa.String(), nullable=False),
        sa.Column('fact_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['conflict_id'], ['document_conflicts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['fact_id'], ['document_facts.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('conflict_id', 'fact_id')
    )


def downgrade() -> None:
    op.drop_table('conflict_facts')
    op.drop_index(op.f('ix_document_conflicts_status'), table_name='document_conflicts')
    op.drop_index(op.f('ix_document_conflicts_attribute'), table_name='document_conflicts')
    op.drop_index(op.f('ix_document_conflicts_subject'), table_name='document_conflicts')
    op.drop_index(op.f('ix_document_conflicts_id'), table_name='document_conflicts')
    op.drop_table('document_conflicts')
    op.drop_index(op.f('ix_document_facts_fact_type'), table_name='document_facts')
    op.drop_index(op.f('ix_document_facts_attribute'), table_name='document_facts')
    op.drop_index(op.f('ix_document_facts_subject'), table_name='document_facts')
    op.drop_index(op.f('ix_document_facts_chunk_id'), table_name='document_facts')
    op.drop_index(op.f('ix_document_facts_document_id'), table_name='document_facts')
    op.drop_index(op.f('ix_document_facts_id'), table_name='document_facts')
    op.drop_table('document_facts')
