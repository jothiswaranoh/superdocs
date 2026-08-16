"""Add FAT protocol builder tables

Revision ID: 0010
Revises: 0009
Create Date: 2026-08-15 04:55:00.000000

This migration:
1. Creates fat_projects table.
2. Creates fat_requirements table.
3. Creates fat_test_steps table.
4. Creates fat_requirement_test_steps junction table.
5. Creates fat_test_result_attachments table.
6. Creates fat_deviations table.
7. Creates fat_signoffs table.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = '0010'
down_revision: Union[str, None] = '0009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. fat_projects
    op.create_table(
        'fat_projects',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('status', sa.String(), nullable=False, server_default='draft'),
        sa.Column('equipment_document_id', sa.String(), nullable=True),
        sa.Column('requirements_document_id', sa.String(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=True, server_default='engineer'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['equipment_document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['requirements_document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fat_projects_id'), 'fat_projects', ['id'], unique=False)
    op.create_index(op.f('ix_fat_projects_name'), 'fat_projects', ['name'], unique=False)
    op.create_index(op.f('ix_fat_projects_status'), 'fat_projects', ['status'], unique=False)

    # 2. fat_requirements
    op.create_table(
        'fat_requirements',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('fat_project_id', sa.String(), nullable=False),
        sa.Column('requirement_code', sa.String(), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('category', sa.String(), nullable=False, server_default='General'),
        sa.Column('priority', sa.String(), nullable=False, server_default='high'),
        sa.Column('status', sa.String(), nullable=False, server_default='uncovered'),
        sa.Column('source_document_id', sa.String(), nullable=True),
        sa.Column('source_chunk_id', sa.String(), nullable=True),
        sa.Column('page_number', sa.Integer(), nullable=True),
        sa.Column('section', sa.String(), nullable=True),
        sa.Column('source_text', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['fat_project_id'], ['fat_projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['source_document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fat_requirements_id'), 'fat_requirements', ['id'], unique=False)
    op.create_index(op.f('ix_fat_requirements_fat_project_id'), 'fat_requirements', ['fat_project_id'], unique=False)
    op.create_index(op.f('ix_fat_requirements_requirement_code'), 'fat_requirements', ['requirement_code'], unique=False)

    # 3. fat_test_steps
    op.create_table(
        'fat_test_steps',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('fat_project_id', sa.String(), nullable=False),
        sa.Column('step_number', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('procedure', sa.Text(), nullable=False),
        sa.Column('acceptance_criteria', sa.Text(), nullable=False),
        sa.Column('expected_result', sa.Text(), nullable=False),
        sa.Column('actual_result', sa.Text(), nullable=True),
        sa.Column('result_status', sa.String(), nullable=False, server_default='pending'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('status', sa.String(), nullable=False, server_default='pending'),
        sa.Column('source_chunk_ids', JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['fat_project_id'], ['fat_projects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fat_test_steps_id'), 'fat_test_steps', ['id'], unique=False)
    op.create_index(op.f('ix_fat_test_steps_fat_project_id'), 'fat_test_steps', ['fat_project_id'], unique=False)
    op.create_index(op.f('ix_fat_test_steps_step_number'), 'fat_test_steps', ['step_number'], unique=False)
    op.create_index(op.f('ix_fat_test_steps_result_status'), 'fat_test_steps', ['result_status'], unique=False)

    # 4. fat_requirement_test_steps junction
    op.create_table(
        'fat_requirement_test_steps',
        sa.Column('requirement_id', sa.String(), nullable=False),
        sa.Column('test_step_id', sa.String(), nullable=False),
        sa.ForeignKeyConstraint(['requirement_id'], ['fat_requirements.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['test_step_id'], ['fat_test_steps.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('requirement_id', 'test_step_id')
    )

    # 5. fat_test_result_attachments
    op.create_table(
        'fat_test_result_attachments',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('test_step_id', sa.String(), nullable=False),
        sa.Column('file_name', sa.String(), nullable=False),
        sa.Column('storage_path', sa.String(), nullable=False),
        sa.Column('content_type', sa.String(), nullable=False, server_default='image/png'),
        sa.Column('file_size', sa.Integer(), server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['test_step_id'], ['fat_test_steps.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fat_test_result_attachments_id'), 'fat_test_result_attachments', ['id'], unique=False)
    op.create_index(op.f('ix_fat_test_result_attachments_test_step_id'), 'fat_test_result_attachments', ['test_step_id'], unique=False)

    # 6. fat_deviations
    op.create_table(
        'fat_deviations',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('fat_project_id', sa.String(), nullable=False),
        sa.Column('test_step_id', sa.String(), nullable=True),
        sa.Column('deviation_number', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('severity', sa.String(), nullable=False, server_default='high'),
        sa.Column('status', sa.String(), nullable=False, server_default='open'),
        sa.Column('owner', sa.String(), nullable=True, server_default='engineer'),
        sa.Column('resolution', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['fat_project_id'], ['fat_projects.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['test_step_id'], ['fat_test_steps.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fat_deviations_id'), 'fat_deviations', ['id'], unique=False)
    op.create_index(op.f('ix_fat_deviations_fat_project_id'), 'fat_deviations', ['fat_project_id'], unique=False)
    op.create_index(op.f('ix_fat_deviations_deviation_number'), 'fat_deviations', ['deviation_number'], unique=False)

    # 7. fat_signoffs
    op.create_table(
        'fat_signoffs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('fat_project_id', sa.String(), nullable=False),
        sa.Column('role', sa.String(), nullable=False),
        sa.Column('representative_name', sa.String(), nullable=False),
        sa.Column('signature_data', sa.Text(), nullable=True),
        sa.Column('signed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['fat_project_id'], ['fat_projects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fat_signoffs_id'), 'fat_signoffs', ['id'], unique=False)
    op.create_index(op.f('ix_fat_signoffs_fat_project_id'), 'fat_signoffs', ['fat_project_id'], unique=False)


def downgrade() -> None:
    op.drop_table('fat_signoffs')
    op.drop_table('fat_deviations')
    op.drop_table('fat_test_result_attachments')
    op.drop_table('fat_requirement_test_steps')
    op.drop_table('fat_test_steps')
    op.drop_table('fat_requirements')
    op.drop_table('fat_projects')
