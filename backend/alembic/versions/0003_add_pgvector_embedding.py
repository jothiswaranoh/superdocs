"""Enable pgvector extension and add embedding column to document_chunks

Revision ID: 0003
Revises: 0002
Create Date: 2026-08-09 07:00:00.000000

This migration:
1. Enables the pgvector extension (requires pgvector/pgvector:pg15 image).
2. Adds an 'embedding' column of type vector(1536) to document_chunks.
3. Creates an IVFFlat index for fast approximate nearest-neighbour search
   using cosine distance. The default lists=100 is a good starting point;
   tune it based on data volume (rule of thumb: sqrt(row_count)).
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '0003'
down_revision: Union[str, None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Embedding dimension — must match EMBEDDING_DIMENSION in config / env.
# Default: 1536 (OpenAI text-embedding-3-small).
EMBEDDING_DIMENSION = 1536


def upgrade() -> None:
    # 1. Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # 2. Add embedding column to document_chunks
    op.execute(
        f"ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS "
        f"embedding vector({EMBEDDING_DIMENSION})"
    )

    # 3. Create IVFFlat index for cosine similarity search.
    #    Only indexes rows that already have an embedding (non-null).
    #    Using IF NOT EXISTS guard so retries are safe.
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_document_chunks_embedding_ivfflat "
        "ON document_chunks USING ivfflat (embedding vector_cosine_ops) "
        "WITH (lists = 100)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_document_chunks_embedding_ivfflat")
    op.execute("ALTER TABLE document_chunks DROP COLUMN IF EXISTS embedding")
    # Note: we intentionally do NOT drop the vector extension on downgrade
    # because other tables may depend on it.
