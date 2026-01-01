"""Embedding and vectorization functionality for the RAG system."""

import asyncio
from typing import List, Dict, Any, Optional
import numpy as np
from openai import AsyncOpenAI
from app.core.config import settings
from app.models.models import DocumentChunk


class EmbeddingService:
    """Handles text embedding and vectorization."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_embedding_model
        self.dimension = settings.vector_dimension
        self.batch_size = 100  # Process embeddings in batches
    
    async def get_embedding(self, text: str) -> List[float]:
        """Get embedding for a single text."""
        try:
            response = await self.client.embeddings.create(
                model=self.model,
                input=text.strip(),
                timeout=10.0  # Add timeout to prevent hanging
            )
            return response.data[0].embedding
        
        except Exception as e:
            raise Exception(f"Error getting embedding: {str(e)}")
    
    async def get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings for multiple texts in batch."""
        try:
            # Clean texts
            cleaned_texts = [text.strip() for text in texts if text.strip()]
            
            if not cleaned_texts:
                return []
            
            response = await self.client.embeddings.create(
                model=self.model,
                input=cleaned_texts,
                timeout=15.0  # Add timeout for batch operations
            )
            
            # Return embeddings in the same order as input texts
            embeddings = [data.embedding for data in response.data]
            return embeddings
        
        except Exception as e:
            raise Exception(f"Error getting batch embeddings: {str(e)}")
    
    async def vectorize_chunks(self, chunks: List[DocumentChunk]) -> List[Dict[str, Any]]:
        """Vectorize document chunks."""
        if not chunks:
            return []
        
        # Extract text content from chunks
        texts = [chunk.content for chunk in chunks]
        
        # Get embeddings in batches
        all_embeddings = []
        for i in range(0, len(texts), self.batch_size):
            batch_texts = texts[i:i + self.batch_size]
            batch_embeddings = await self.get_embeddings_batch(batch_texts)
            all_embeddings.extend(batch_embeddings)
        
        # Combine chunks with their embeddings
        vectorized_chunks = []
        for i, chunk in enumerate(chunks):
            if i < len(all_embeddings):
                vectorized_chunks.append({
                    "content": chunk.content,
                    "embedding": all_embeddings[i],
                    "metadata": chunk.metadata,
                    "chunk_index": chunk.chunk_index
                })
        
        return vectorized_chunks
    
    async def vectorize_text(self, text: str) -> List[float]:
        """Vectorize a single text string."""
        return await self.get_embedding(text)
    
    def calculate_similarity(
        self, 
        embedding1: List[float], 
        embedding2: List[float], 
        metric: str = "cosine"
    ) -> float:
        """Calculate similarity between two embeddings."""
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        if metric == "cosine":
            # Cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
        
        elif metric == "euclidean":
            # Euclidean distance (converted to similarity)
            distance = np.linalg.norm(vec1 - vec2)
            return 1.0 / (1.0 + distance)
        
        elif metric == "dot_product":
            # Dot product similarity
            return np.dot(vec1, vec2)
        
        else:
            raise ValueError(f"Unsupported similarity metric: {metric}")
    
    async def validate_embedding_dimension(self, embedding: List[float]) -> bool:
        """Validate that embedding has the correct dimension."""
        return len(embedding) == self.dimension
    
    def get_embedding_stats(self, embeddings: List[List[float]]) -> Dict[str, Any]:
        """Get statistics about a set of embeddings."""
        if not embeddings:
            return {
                "count": 0,
                "dimension": self.dimension,
                "mean_magnitude": 0.0,
                "std_magnitude": 0.0
            }
        
        embeddings_array = np.array(embeddings)
        magnitudes = np.linalg.norm(embeddings_array, axis=1)
        
        return {
            "count": len(embeddings),
            "dimension": self.dimension,
            "mean_magnitude": float(np.mean(magnitudes)),
            "std_magnitude": float(np.std(magnitudes)),
            "min_magnitude": float(np.min(magnitudes)),
            "max_magnitude": float(np.max(magnitudes))
        }


# Global embedding service instance
embedding_service = EmbeddingService()

