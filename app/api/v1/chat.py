"""RAG and chat endpoints."""

from fastapi import APIRouter, HTTPException, Depends

from app.core.dependencies import get_settings, verify_mongodb_connection, verify_openai_key, require_auth
from app.core.config import Settings
from app.services.rag import rag_service
from app.models.models import ChatRequest, ChatResponse


router = APIRouter(prefix="/chat", tags=["RAG & Chat"])


@router.post("/completion", response_model=ChatResponse)
async def chat_completion(
    request: ChatRequest,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = require_auth()
):
    """Generate a response using RAG."""
    try:
        return await rag_service.generate_response(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/answer")
async def answer_question(
    question: str,
    index_name: str,
    include_sources: bool = True,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = require_auth()
):
    """Answer a question with source information."""
    try:
        return await rag_service.answer_question_with_sources(
            question=question,
            index_name=index_name,
            include_sources=include_sources
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/summarize/{index_name}")
async def summarize_index(
    index_name: str,
    query: str = None,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = require_auth()
):
    """Generate a summary of documents in an index."""
    try:
        summary = await rag_service.generate_summary(index_name, query)
        return {
            "index_name": index_name,
            "query": query,
            "summary": summary
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/questions/{index_name}")
async def generate_questions(
    index_name: str,
    num_questions: int = 5,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = require_auth()
):
    """Generate sample questions based on documents in an index."""
    try:
        questions = await rag_service.generate_questions(index_name, num_questions)
        return {
            "index_name": index_name,
            "num_questions": len(questions),
            "questions": questions
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
