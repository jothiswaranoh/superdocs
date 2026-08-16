"""Add compliance engine tables

Revision ID: 0009
Revises: 0008
Create Date: 2026-08-15 04:50:00.000000

This migration:
1. Creates compliance_rule_sets table.
2. Creates compliance_rules table.
3. Creates compliance_runs table.
4. Creates compliance_findings table.
5. Creates compliance_finding_sources table.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0009'
down_revision: Union[str, None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. compliance_rule_sets
    op.create_table(
        'compliance_rule_sets',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('version', sa.Integer(), server_default='1'),
        sa.Column('enabled', sa.Boolean(), server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_compliance_rule_sets_id'), 'compliance_rule_sets', ['id'], unique=False)
    op.create_index(op.f('ix_compliance_rule_sets_name'), 'compliance_rule_sets', ['name'], unique=False)
    op.create_index(op.f('ix_compliance_rule_sets_enabled'), 'compliance_rule_sets', ['enabled'], unique=False)

    # 2. compliance_rules
    op.create_table(
        'compliance_rules',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('rule_set_id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('rule_text', sa.Text(), nullable=False),
        sa.Column('category', sa.String(), nullable=False, server_default='General'),
        sa.Column('severity', sa.String(), nullable=False, server_default='high'),
        sa.Column('rule_type', sa.String(), nullable=False, server_default='presence'),
        sa.Column('version', sa.Integer(), server_default='1'),
        sa.Column('enabled', sa.Boolean(), server_default='true'),
        sa.Column('metadata', JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['rule_set_id'], ['compliance_rule_sets.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_compliance_rules_id'), 'compliance_rules', ['id'], unique=False)
    op.create_index(op.f('ix_compliance_rules_rule_set_id'), 'compliance_rules', ['rule_set_id'], unique=False)
    op.create_index(op.f('ix_compliance_rules_name'), 'compliance_rules', ['name'], unique=False)

    # 3. compliance_runs
    op.create_table(
        'compliance_runs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('research_run_id', sa.String(), nullable=True),
        sa.Column('rule_set_id', sa.String(), nullable=False),
        sa.Column('rule_set_version', sa.Integer(), server_default='1'),
        sa.Column('status', sa.String(), nullable=False, server_default='pending'),
        sa.Column('current_rule', sa.String(), nullable=True),
        sa.Column('completed_rules', JSONB(), nullable=True),
        sa.Column('findings_count', sa.Integer(), server_default='0'),
        sa.Column('workflow_state', JSONB(), nullable=True),
        sa.Column('last_checkpoint_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('recovery_count', sa.Integer(), server_default='0'),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['research_run_id'], ['research_runs.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['rule_set_id'], ['compliance_rule_sets.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_compliance_runs_id'), 'compliance_runs', ['id'], unique=False)
    op.create_index(op.f('ix_compliance_runs_rule_set_id'), 'compliance_runs', ['rule_set_id'], unique=False)
    op.create_index(op.f('ix_compliance_runs_status'), 'compliance_runs', ['status'], unique=False)

    # 4. compliance_findings
    op.create_table(
        'compliance_findings',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('compliance_run_id', sa.String(), nullable=False),
        sa.Column('rule_id', sa.String(), nullable=False),
        sa.Column('rule_version', sa.Integer(), server_default='1'),
        sa.Column('rule_name', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False, server_default='insufficient_evidence'),
        sa.Column('severity', sa.String(), nullable=False, server_default='high'),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('details', sa.Text(), nullable=True),
        sa.Column('confidence', sa.Float(), server_default='1.0'),
        sa.Column('review_status', sa.String(), nullable=False, server_default='pending'),
        sa.Column('reviewer', sa.String(), nullable=True),
        sa.Column('reviewer_notes', sa.Text(), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['compliance_run_id'], ['compliance_runs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['rule_id'], ['compliance_rules.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_compliance_findings_id'), 'compliance_findings', ['id'], unique=False)
    op.create_index(op.f('ix_compliance_findings_compliance_run_id'), 'compliance_findings', ['compliance_run_id'], unique=False)
    op.create_index(op.f('ix_compliance_findings_rule_id'), 'compliance_findings', ['rule_id'], unique=False)
    op.create_index(op.f('ix_compliance_findings_status'), 'compliance_findings', ['status'], unique=False)

    # 5. compliance_finding_sources
    op.create_table(
        'compliance_finding_sources',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('finding_id', sa.String(), nullable=False),
        sa.Column('document_id', sa.String(), nullable=False),
        sa.Column('chunk_id', sa.String(), nullable=False),
        sa.Column('document_name', sa.String(), nullable=False),
        sa.Column('page_number', sa.Integer(), nullable=True),
        sa.Column('section', sa.String(), nullable=True),
        sa.Column('source_text', sa.Text(), nullable=False),
        sa.Column('relevance', sa.Float(), server_default='1.0'),
        sa.ForeignKeyConstraint(['finding_id'], ['compliance_findings.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_compliance_finding_sources_id'), 'compliance_finding_sources', ['id'], unique=False)
    op.create_index(op.f('ix_compliance_finding_sources_finding_id'), 'compliance_finding_sources', ['finding_id'], unique=False)


def downgrade() -> None:
    op.drop_table('compliance_finding_sources')
    op.drop_table('compliance_findings')
    op.drop_table('compliance_runs')
    op.drop_table('compliance_rules')
    op.drop_table('compliance_rule_sets')
