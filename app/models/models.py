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


# Telegram Bot Models
class TelegramBotCreate(BaseModel):
    """Model for creating a new Telegram bot."""
    bot_token: str = Field(..., description="Telegram bot token")
    bot_name: str = Field(..., description="Name for the bot")
    index_name: str = Field(..., description="Index to use for RAG queries")
    webhook_url: Optional[str] = Field(None, description="Webhook URL for the bot")
    description: Optional[str] = Field(None, description="Description of the bot")


class TelegramBotResponse(BaseModel):
    """Response model for Telegram bot operations."""
    bot_id: str
    bot_name: str
    bot_username: str
    index_name: str
    is_active: bool
    created_at: str
    webhook_url: Optional[str] = None
    description: Optional[str] = None


class TelegramBotUpdate(BaseModel):
    """Model for updating a Telegram bot."""
    bot_name: Optional[str] = Field(None, description="New name for the bot")
    index_name: Optional[str] = Field(None, description="New index to use")
    webhook_url: Optional[str] = Field(None, description="New webhook URL")
    description: Optional[str] = Field(None, description="New description")
    is_active: Optional[bool] = Field(None, description="Whether the bot is active")


class TelegramWebhookUpdate(BaseModel):
    """Model for Telegram webhook updates."""
    update_id: int
    message: Optional[Dict[str, Any]] = None
    edited_message: Optional[Dict[str, Any]] = None
    channel_post: Optional[Dict[str, Any]] = None
    edited_channel_post: Optional[Dict[str, Any]] = None


class TelegramBotStats(BaseModel):
    """Model for Telegram bot statistics."""
    bot_id: str
    total_messages: int
    active_users: int
    last_activity: Optional[str] = None
    created_at: str


# WhatsApp models
class WhatsAppTemplateMessageRequest(BaseModel):
    """Request model for sending a WhatsApp template message."""

    to: str = Field(..., description="Destination phone number in international format, e.g., 233540202096")
    template_name: str = Field(..., description="WhatsApp approved template name")
    language_code: str = Field("en_US", description="Template language code, e.g., en_US")
    messaging_product: str = Field("whatsapp", description="Messaging product, must be 'whatsapp'")


class WhatsAppTemplateMessageResponse(BaseModel):
    """Response model for WhatsApp template message send operations."""

    success: bool
    to: str
    template_name: str
    raw_response: Dict[str, Any]


# MCP Tool Models
class CapabilityInputSchema(BaseModel):
    """Input schema for a capability."""
    field_name: str = Field(..., description="Name of the input field")
    field_type: str = Field(..., description="Type of the field (string, number, boolean, object, array)")
    description: str = Field(..., description="Description of what this input does")
    required: bool = Field(True, description="Whether this field is required")
    default: Optional[Any] = Field(None, description="Default value if not provided")


class CapabilityOutputSchema(BaseModel):
    """Output schema for a capability."""
    field_name: str = Field(..., description="Name of the output field")
    field_type: str = Field(..., description="Type of the field")
    description: str = Field(..., description="Description of the output")


class CapabilityCreate(BaseModel):
    """Model for creating a new capability."""
    name: str = Field(..., description="Name of the capability", min_length=1, max_length=100)
    description: str = Field(..., description="Description of what this capability does")
    prompt_template: str = Field(..., description="Prompt template with {variable} placeholders")
    input_schema: List[CapabilityInputSchema] = Field(default_factory=list, description="Input parameters")
    output_schema: List[CapabilityOutputSchema] = Field(default_factory=list, description="Expected output structure")
    execution_type: str = Field("llm", description="Execution type: llm, api_call, function, hybrid")
    api_config: Optional[Dict[str, Any]] = Field(None, description="API configuration if execution_type is api_call")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")


class CapabilityResponse(BaseModel):
    """Response model for capability operations."""
    capability_id: str
    name: str
    description: str
    prompt_template: str
    input_schema: List[CapabilityInputSchema]
    output_schema: List[CapabilityOutputSchema]
    execution_type: str
    api_config: Optional[Dict[str, Any]] = None
    tags: List[str]
    created_at: str
    updated_at: str
    usage_count: int = 0


class ToolCreate(BaseModel):
    """Model for creating a new tool."""
    name: str = Field(..., description="Name of the tool", min_length=1, max_length=100)
    description: str = Field(..., description="Description of the tool")
    version: str = Field("1.0.0", description="Version of the tool")
    capabilities: List[str] = Field(..., description="List of capability IDs to include", min_items=1)
    is_public: bool = Field(False, description="Whether the tool is publicly available")
    category: Optional[str] = Field(None, description="Category of the tool")
    icon_url: Optional[str] = Field(None, description="URL to tool icon")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")


class ToolUpdate(BaseModel):
    """Model for updating a tool."""
    name: Optional[str] = Field(None, description="New name for the tool")
    description: Optional[str] = Field(None, description="New description")
    version: Optional[str] = Field(None, description="New version")
    capabilities: Optional[List[str]] = Field(None, description="Updated list of capability IDs")
    is_public: Optional[bool] = Field(None, description="Update public status")
    category: Optional[str] = Field(None, description="Update category")
    icon_url: Optional[str] = Field(None, description="Update icon URL")
    tags: Optional[List[str]] = Field(None, description="Update tags")


class ToolResponse(BaseModel):
    """Response model for tool operations."""
    tool_id: str
    name: str
    description: str
    version: str
    capabilities: List[CapabilityResponse]
    is_public: bool
    category: Optional[str] = None
    icon_url: Optional[str] = None
    tags: List[str]
    user_id: str
    created_at: str
    updated_at: str
    usage_count: int = 0
    total_executions: int = 0


class ToolExecutionRequest(BaseModel):
    """Model for executing a tool."""
    tool_id: str = Field(..., description="ID of the tool to execute")
    capability_name: Optional[str] = Field(None, description="Specific capability to execute (if not provided, auto-selects)")
    inputs: Dict[str, Any] = Field(..., description="Input parameters for the capability")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context (e.g., RAG results)")
    index_name: Optional[str] = Field(None, description="Index name for RAG context retrieval")


class ToolExecutionResponse(BaseModel):
    """Response model for tool execution."""
    execution_id: str
    tool_id: str
    capability_name: str
    inputs: Dict[str, Any]
    output: Dict[str, Any]
    execution_time: float
    tokens_used: Optional[int] = None
    success: bool
    error: Optional[str] = None
    timestamp: str
