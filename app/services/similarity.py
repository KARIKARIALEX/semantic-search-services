"""Similarity search and comparison tools for the RAG system."""

import numpy as np
from typing import List, Dict, Any, Optional
from sklearn.metrics.pairwise import cosine_similarity, euclidean_distances
from sklearn.metrics.pairwise import linear_kernel
from app.models.models import SimilarityMetric, SimilarityRequest, SimilarityResult
from app.services.embeddings import embedding_service
from app.services.database import db_manager


class SimilarityService:
    """Handles similarity search and comparison operations."""
    
    def __init__(self):
        self.embedding_service = embedding_service
    
    async def search_similar_documents(
        self, 
        request: SimilarityRequest,
        user_id: str
    ) -> List[SimilarityResult]:
        """Search for similar documents using vector similarity."""
        # Get query embedding
        query_embedding = await self.embedding_service.get_embedding(request.query)
        
        # Search in the specified index
        results = await db_manager.search_similar_chunks(
            index_name=request.index_name,
            user_id=user_id,
            query_embedding=query_embedding,
            top_k=request.top_k,
            threshold=request.threshold
        )
        
        # Apply similarity metric if needed
        if request.similarity_metric != SimilarityMetric.COSINE:
            results = await self._apply_similarity_metric(
                results, query_embedding, request.similarity_metric
            )
        
        return results
    
    async def _apply_similarity_metric(
        self, 
        results: List[SimilarityResult], 
        query_embedding: List[float], 
        metric: SimilarityMetric
    ) -> List[SimilarityResult]:
        """Apply different similarity metrics to results."""
        if metric == SimilarityMetric.COSINE:
            # Results already have cosine similarity
            return results
        
        # Get embeddings for all results
        result_embeddings = []
        for result in results:
            # We need to get the embedding from the database
            # For now, we'll recalculate similarity with the new metric
            embedding = await self._get_document_embedding(
                result.metadata.get("filename", ""), 
                result.chunk_index
            )
            if embedding:
                result_embeddings.append(embedding)
            else:
                result_embeddings.append(None)
        
        # Recalculate similarities with the new metric
        updated_results = []
        for i, result in enumerate(results):
            if result_embeddings[i]:
                new_similarity = self.embedding_service.calculate_similarity(
                    query_embedding, 
                    result_embeddings[i], 
                    metric.value
                )
                
                updated_result = SimilarityResult(
                    content=result.content,
                    similarity_score=new_similarity,
                    metadata=result.metadata,
                    chunk_index=result.chunk_index
                )
                updated_results.append(updated_result)
        
        # Sort by new similarity scores
        updated_results.sort(key=lambda x: x.similarity_score, reverse=True)
        return updated_results
    
    async def _get_document_embedding(
        self, 
        filename: str, 
        chunk_index: int
    ) -> Optional[List[float]]:
        """Get embedding for a specific document chunk."""
        # This would require querying the database for the specific embedding
        # For now, we'll return None and handle this in the main search
        return None
    
    async def compare_documents(
        self, 
        text1: str, 
        text2: str, 
        metric: SimilarityMetric = SimilarityMetric.COSINE
    ) -> float:
        """Compare similarity between two text documents."""
        # Get embeddings for both texts
        embedding1 = await self.embedding_service.get_embedding(text1)
        embedding2 = await self.embedding_service.get_embedding(text2)
        
        # Calculate similarity
        return self.embedding_service.calculate_similarity(
            embedding1, embedding2, metric.value
        )
    
    async def find_duplicate_documents(
        self, 
        index_name: str, 
        threshold: float = 0.95
    ) -> List[Dict[str, Any]]:
        """Find potential duplicate documents in an index."""
        # This would require comparing all document pairs
        # For now, return empty list
        return []
    
    async def cluster_documents(
        self, 
        index_name: str, 
        n_clusters: int = 5
    ) -> Dict[str, Any]:
        """Cluster documents based on similarity."""
        # This would require implementing clustering algorithms
        # For now, return empty result
        return {
            "clusters": [],
            "n_clusters": n_clusters,
            "silhouette_score": 0.0
        }
    
    def calculate_similarity_matrix(
        self, 
        embeddings: List[List[float]], 
        metric: SimilarityMetric = SimilarityMetric.COSINE
    ) -> np.ndarray:
        """Calculate similarity matrix for a set of embeddings."""
        embeddings_array = np.array(embeddings)
        
        if metric == SimilarityMetric.COSINE:
            return cosine_similarity(embeddings_array)
        
        elif metric == SimilarityMetric.EUCLIDEAN:
            distances = euclidean_distances(embeddings_array)
            # Convert distances to similarities
            return 1.0 / (1.0 + distances)
        
        elif metric == SimilarityMetric.DOT_PRODUCT:
            return linear_kernel(embeddings_array)
        
        else:
            raise ValueError(f"Unsupported metric: {metric}")
    
    async def get_similarity_distribution(
        self, 
        index_name: str, 
        sample_size: int = 100
    ) -> Dict[str, Any]:
        """Get distribution of similarity scores in an index."""
        # This would require sampling documents and calculating similarities
        # For now, return empty result
        return {
            "mean_similarity": 0.0,
            "std_similarity": 0.0,
            "min_similarity": 0.0,
            "max_similarity": 0.0,
            "sample_size": sample_size
        }


# Global similarity service instance
similarity_service = SimilarityService()

