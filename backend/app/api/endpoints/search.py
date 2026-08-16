from fastapi import APIRouter, Query, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import get_db
from app.schemas.document_chunk import SearchResponse, SearchResultItem
from app.models.document import Document

router = APIRouter()

@router.get("/search", response_model=SearchResponse, tags=["Search"])
async def search_documents(
    q: str = Query(..., description="Search query"),
    db: Session = Depends(get_db)
):
    """
    GET /api/search?q=...
    Basic keyword search across chunks using Postgres to_tsvector.
    """
    sql = text("""
        SELECT 
            d.id as document_id, 
            d.original_filename as document_name, 
            c.id as chunk_id, 
            c.content, 
            c.page_number, 
            c.section
        FROM document_chunks c
        JOIN documents d ON c.document_id = d.id
        WHERE to_tsvector('english', c.content) @@ plainto_tsquery('english', :query)
        LIMIT 50
    """)
    
    result = db.execute(sql, {"query": q}).fetchall()
    
    items = []
    for row in result:
        items.append(
            SearchResultItem(
                document_id=row.document_id,
                document_name=row.document_name,
                chunk_id=row.chunk_id,
                content=row.content,
                page_number=row.page_number,
                section=row.section
            )
        )
        
    return SearchResponse(items=items)
