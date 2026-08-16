"""
RetrievalService — Phase 3

Isolated service for semantic (vector) similarity search.
All pgvector SQL lives here. Endpoints never touch vector SQL directly.

Search flow:
    query text
        → EmbeddingService.generate_embedding()
        → cosine similarity search via pgvector <=> operator
        → top-K results with provenance (document, page, section)
        → filtered by SIMILARITY_THRESHOLD
"""
from typing import List, Optional
from sqlalchemy import text
from sqlalchemy.orm import Session
from loguru import logger

from app.core.config import settings
from app.services.embedding_service import embedding_service
from app.schemas.document_chunk import SearchResultItem


class RetrievalService:
    """Performs semantic similarity search using pgvector."""

    def search(
        self,
        db: Session,
        query: str,
        limit: Optional[int] = None,
        threshold: Optional[float] = None,
    ) -> List[SearchResultItem]:
        """
        Perform semantic search for the given natural-language query.

        Args:
            db:        SQLAlchemy session.
            query:     Natural-language search query.
            limit:     Maximum number of results (defaults to EMBEDDING_TOP_K).
            threshold: Minimum similarity score 0–1 (defaults to SIMILARITY_THRESHOLD).

        Returns:
            List of SearchResultItem ordered by descending similarity.
        """
        top_k = limit if limit is not None else settings.EMBEDDING_TOP_K
        min_similarity = threshold if threshold is not None else settings.SIMILARITY_THRESHOLD

        if not query or not query.strip():
            return []

        # 1. Generate embedding for the query
        try:
            query_embedding = embedding_service.generate_embedding(query)
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            raise RuntimeError(f"Could not generate query embedding: {e}") from e

        # 2. Format embedding as a Postgres-compatible vector literal
        embedding_str = "[" + ",".join(str(v) for v in query_embedding) + "]"

        # 3. Vector similarity search using pgvector cosine distance (<=>).
        #    cosine_similarity = 1 - cosine_distance
        #    Results ordered from most to least similar.
        sql = text("""
            SELECT
                d.id            AS document_id,
                d.original_filename AS document_name,
                c.id            AS chunk_id,
                c.content,
                c.page_number,
                c.section,
                1 - (c.embedding <=> CAST(:embedding AS vector)) AS similarity
            FROM document_chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE c.embedding IS NOT NULL
              AND 1 - (c.embedding <=> CAST(:embedding AS vector)) >= :threshold
            ORDER BY similarity DESC
            LIMIT :limit
        """)

        try:
            rows = db.execute(
                sql,
                {
                    "embedding": embedding_str,
                    "threshold": min_similarity,
                    "limit": top_k,
                },
            ).fetchall()
        except Exception as e:
            logger.error(f"Vector search query failed: {e}")
            raise RuntimeError(f"Vector search failed: {e}") from e

        results = []
        for row in rows:
            results.append(
                SearchResultItem(
                    document_id=row.document_id,
                    document_name=row.document_name,
                    chunk_id=row.chunk_id,
                    content=row.content,
                    page_number=row.page_number,
                    section=row.section,
                    similarity=round(float(row.similarity), 4),
                )
            )

        logger.info(
            f"Semantic search '{query[:50]}...' → {len(results)} results "
            f"(threshold={min_similarity}, limit={top_k})"
        )
        return results


# Singleton instance
retrieval_service = RetrievalService()
