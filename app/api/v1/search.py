"""Search and similarity endpoints."""

from fastapi import APIRouter, HTTPException, Depends

from app.core.dependencies import get_settings, verify_mongodb_connection, verify_openai_key, require_auth
from app.core.config import Settings
from app.services.database import db_manager
from app.services.embeddings import embedding_service
from app.services.faiss_index import faiss_manager
from app.models.models import SimilarityRequest, SimilarityResponse, SimilarityResult, SimilarityMetric


router = APIRouter(prefix="/search", tags=["Search & Similarity"])


@router.post("/similarity", response_model=SimilarityResponse)
async def search_similar(
    request: SimilarityRequest,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = Depends(require_auth())
):
    """Search for similar documents using FAISS with MongoDB fallback."""
    try:
        # Try FAISS first
        query_embedding = await embedding_service.get_embedding(request.query)
        faiss_results = faiss_manager.search(request.index_name, query_embedding, top_k=request.top_k, user_id=current_user["id"])
        
        results = []
        if faiss_results:
            # Use FAISS results
            for r in faiss_results:
                meta = r.get("meta", {})
                score = r.get("score", 0.0)
                if request.threshold is not None and score < request.threshold:
                    continue
                results.append(
                    SimilarityResult(
                        content=meta.get("content", ""),
                        similarity_score=score,
                        metadata=meta.get("metadata", {}),
                        chunk_index=meta.get("chunk_index", 0)
                    )
                )
        else:
            # Fallback to MongoDB similarity search
            print(f"FAISS returned no results for {request.index_name}, falling back to MongoDB")
            mongo_results = await db_manager.search_similar_chunks(
                index_name=request.index_name,
                user_id=current_user["id"],
                query_embedding=query_embedding,
                top_k=request.top_k,
                threshold=request.threshold
            )
            results = mongo_results
        
        return SimilarityResponse(
            query=request.query,
            index_name=request.index_name,
            similarity_metric=request.similarity_metric.value,
            results=results,
            total_results=len(results)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compare")
async def compare_documents(
    text1: str,
    text2: str,
    metric: SimilarityMetric = SimilarityMetric.COSINE,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_openai_key),
    current_user: dict = Depends(require_auth())
):
    """Compare similarity between two text documents."""
    try:
        from app.services.similarity import similarity_service
        similarity_score = await similarity_service.compare_documents(text1, text2, metric)
        
        return {
            "text1": text1[:100] + "..." if len(text1) > 100 else text1,
            "text2": text2[:100] + "..." if len(text2) > 100 else text2,
            "similarity_metric": metric.value,
            "similarity_score": similarity_score
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
