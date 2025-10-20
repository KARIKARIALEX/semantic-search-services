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
    current_user: dict = Depends(require_auth())
):
    """Generate a response using RAG."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Generating RAG response for user: {user_id}, index: {request.index_name}")
        
        return await rag_service.generate_response(request, user_id)
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in chat completion: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate response: {str(e)}")


@router.post("/answer")
async def answer_question(
    question: str,
    index_name: str,
    include_sources: bool = True,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = Depends(require_auth())
):
    """Answer a question with source information."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Answering question for user: {user_id}, index: {index_name}")
        
        return await rag_service.answer_question_with_sources(
            question=question,
            index_name=index_name,
            user_id=user_id,
            include_sources=include_sources
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error answering question: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to answer question: {str(e)}")


@router.post("/summarize/{index_name}")
async def summarize_index(
    index_name: str,
    query: str = None,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = Depends(require_auth())
):
    """Generate a summary of documents in an index."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Generating summary for user: {user_id}, index: {index_name}")
        
        summary = await rag_service.generate_summary(index_name, user_id, query)
        return {
            "index_name": index_name,
            "query": query,
            "summary": summary
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error generating summary: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate summary: {str(e)}")


@router.post("/questions/{index_name}")
async def generate_questions(
    index_name: str,
    num_questions: int = 5,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = Depends(require_auth())
):
    """Generate sample questions based on documents in an index."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Generating questions for user: {user_id}, index: {index_name}")
        
        questions = await rag_service.generate_questions(index_name, user_id, num_questions)
        return {
            "index_name": index_name,
            "num_questions": len(questions),
            "questions": questions
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error generating questions: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate questions: {str(e)}")
