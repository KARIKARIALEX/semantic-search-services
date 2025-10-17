"""Pydantic models for the RAG system."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class SimilarityMetric(str, Enum):
    """Available similarity metrics."""
    COSINE = "cosine"
    EUCLIDEAN = "euclidean"
    DOT_PRODUCT = "dot_product"


class IndexCreate(BaseModel):
    """Model for creating a new index."""
    index_name: str = Field(..., description="Name of the index to create")
    description: Optional[str] = Field(None, description="Description of the index")


class IndexResponse(BaseModel):
    """Response model for index operations."""
    index_name: str
    created_at: str
    document_count: int
    description: Optional[str] = None


class DocumentChunk(BaseModel):
    """Model for document chunks."""
    content: str = Field(..., description="Text content of the chunk")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata for the chunk")
    chunk_index: int = Field(..., description="Index of the chunk in the document")
    image_url: Optional[str] = Field(None, description="URL to the image if this chunk is from an image")
    is_image: bool = Field(False, description="Whether this chunk is from an image file")


class DocumentUpload(BaseModel):
    """Model for document upload response."""
    filename: str
    index_name: str
    chunks_created: int
    processing_time: float
    file_size: int


class SimilarityRequest(BaseModel):
    """Model for similarity search requests."""
    query: str = Field(..., description="Query text to search for")
    index_name: str = Field(..., description="Index to search in")
    similarity_metric: SimilarityMetric = Field(SimilarityMetric.COSINE, description="Similarity metric to use")
    top_k: int = Field(5, ge=1, le=50, description="Number of top results to return")
    threshold: Optional[float] = Field(None, ge=0.0, le=1.0, description="Minimum similarity threshold")


class SimilarityResult(BaseModel):
    """Model for similarity search results."""
    content: str
    similarity_score: float
    metadata: Dict[str, Any]
    chunk_index: int
    image_url: Optional[str] = Field(None, description="URL to the image if this result is from an image")
    is_image: bool = Field(False, description="Whether this result is from an image file")


class SimilarityResponse(BaseModel):
    """Response model for similarity search."""
    query: str
    index_name: str
    similarity_metric: str
    results: List[SimilarityResult]
    total_results: int


class ChatRequest(BaseModel):
    """Model for chat completion requests."""
    query: str = Field(..., description="User query")
    index_name: str = Field(..., description="Index to search in")
    max_tokens: int = Field(500, ge=1, le=4000, description="Maximum tokens for response")
    temperature: float = Field(0.1, ge=0.0, le=2.0, description="Temperature for response generation")
    top_k: int = Field(5, ge=1, le=20, description="Number of relevant chunks to retrieve")


class ChatResponse(BaseModel):
    """Response model for chat completion."""
    query: str
    response: str
    sources: List[SimilarityResult]
    tokens_used: int
    processing_time: float
    images: List[str] = Field(default_factory=list, description="List of image URLs found in the response")


class VectorizeRequest(BaseModel):
    """Model for vectorization requests."""
    index_name: str = Field(..., description="Index to vectorize")
    force_revectorize: bool = Field(False, description="Force re-vectorization of existing documents")


class VectorizeResponse(BaseModel):
    """Response model for vectorization."""
    index_name: str
    documents_processed: int
    vectors_created: int
    processing_time: float


class TextVectorizeRequest(BaseModel):
    """Model for text vectorization requests."""
    index_name: str = Field(..., description="Index to add vectorized text to")
    text: str = Field(..., description="Text content to vectorize and store")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Metadata for the text")
    chunk_size: Optional[int] = Field(None, description="Custom chunk size (uses default if not provided)")
    chunk_overlap: Optional[int] = Field(None, description="Custom chunk overlap (uses default if not provided)")


class TextVectorizeResponse(BaseModel):
    """Response model for text vectorization."""
    index_name: str
    text_preview: str
    chunks_created: int
    vectors_created: int
    processing_time: float


class ErrorResponse(BaseModel):
    """Model for error responses."""
    error: str
    detail: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class HealthResponse(BaseModel):
    """Model for health check response."""
    status: str
    version: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    services: Dict[str, str]

