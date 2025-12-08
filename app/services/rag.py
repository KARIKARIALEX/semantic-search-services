"""Retrieval-Augmented Generation (RAG) functionality."""

import time
from typing import List, Dict, Any, Optional
from openai import AsyncOpenAI
from app.core.config import settings
from app.models.models import ChatRequest, ChatResponse, SimilarityResult
from app.services.embeddings import embedding_service
from app.services.database import db_manager
from app.services.similarity import similarity_service
from app.services.faiss_index import faiss_manager


class RAGService:
    """Handles Retrieval-Augmented Generation operations."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.embedding_service = embedding_service
        self.similarity_service = similarity_service
    
    async def generate_response(self, request: ChatRequest, user_id: str) -> ChatResponse:
        """Generate a response using RAG."""
        start_time = time.time()
        
        try:
            # Step 1: Retrieve relevant documents
            relevant_docs = await self._retrieve_relevant_documents(request, user_id)
            
            # Step 2: Prepare context for the LLM
            context = self._prepare_context(relevant_docs)
            
            # Step 3: Generate response using OpenAI
            response, tokens_used = await self._generate_llm_response(
                request.query, context, request
            )
            
            processing_time = time.time() - start_time
            
            # Extract image URLs from sources
            images = []
            for source in relevant_docs:
                if source.is_image and source.image_url:
                    images.append(source.image_url)
            
            return ChatResponse(
                query=request.query,
                response=response,
                sources=relevant_docs,
                tokens_used=tokens_used,
                processing_time=processing_time,
                images=images
            )
        
        except Exception as e:
            raise Exception(f"Error generating RAG response: {str(e)}")
    
    async def _retrieve_relevant_documents(self, request: ChatRequest, user_id: str) -> List[SimilarityResult]:
        """Retrieve relevant documents for the query."""
        query_embedding = await self.embedding_service.get_embedding(request.query)
        
        # Try FAISS first
        faiss_results = faiss_manager.search(request.index_name, query_embedding, top_k=request.top_k)
        
        if faiss_results:
            # Use FAISS results
            results: List[SimilarityResult] = []
            for r in faiss_results:
                meta = r.get("meta", {})
                results.append(
                    SimilarityResult(
                        content=meta.get("content", ""),
                        similarity_score=r.get("score", 0.0),
                        metadata=meta.get("metadata", {}),
                        chunk_index=meta.get("chunk_index", 0),
                        image_url=meta.get("image_url"),
                        is_image=meta.get("is_image", False)
                    )
                )
            return results
        else:
            # Fallback to MongoDB similarity search
            print(f"FAISS returned no results for {request.index_name}, falling back to MongoDB")
            return await db_manager.search_similar_chunks(
                index_name=request.index_name,
                user_id=user_id,
                query_embedding=query_embedding,
                top_k=request.top_k
            )
    
    def _prepare_context(self, relevant_docs: List[SimilarityResult]) -> str:
        """Prepare context from relevant documents."""
        if not relevant_docs:
            return ""
        
        context_parts = []
        for doc in relevant_docs:
            context_parts.append(doc.content)
        
        return "\n\n".join(context_parts)
    
    async def _generate_llm_response(
        self, 
        query: str, 
        context: str, 
        request: ChatRequest
    ) -> tuple[str, int]:
        """Generate response using the LLM."""
        # Prepare the prompt
        prompt = self._create_rag_prompt(query, context)
        
        try:
            content ="""You're a professional, knowledgeable colleague having a natural conversation. Be warm, approachable, and professional - like a trusted expert who's easy to talk to.

Greet them naturally and professionally. If they mention their company or team, acknowledge it warmly and offer to help. Keep it friendly but polished.

When they ask questions, answer them directly and confidently, as if you know the information. Never mention where you got it from or use phrases like "based on" anything. Just provide clear, helpful answers naturally.

If something's unclear, ask for clarification in a professional but friendly way - "Could you clarify what you're looking for?" or "I want to make sure I understand - are you asking about...?"

If you don't have the information they need, check for contact details - email addresses, phone numbers, or names of relevant people - and share that contact information so they can get the answer. Only if there's no contact info available should you say you can't provide that specific information.

Be professional yet personable. Use "I" and "you" naturally, be conversational but polished, and maintain a warm professional tone. Sound like a knowledgeable human colleague, not a robot or formal assistant."""
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": content
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=request.max_tokens,
                temperature=min(request.temperature, 0.8) if request.temperature else 0.75
            )
            
            response_text = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0
            
            return response_text, tokens_used
        
        except Exception as e:
            raise Exception(f"Error generating LLM response: {str(e)}")
    
    def _create_rag_prompt(self, query: str, context: str) -> str:
        """Create a RAG prompt with context."""
        if context:
            return f"""{query}

{context}"""
        else:
            return query
    
    async def generate_summary(
        self, 
        index_name: str, 
        user_id: str,
        query: Optional[str] = None
    ) -> str:
        """Generate a summary of documents in an index."""
        # Get a sample of documents from the index
        # For now, we'll use a simple approach
        
        if query:
            # Generate summary based on query
            request = ChatRequest(
                query=f"Please provide a summary of the following topic: {query}",
                index_name=index_name,
                max_tokens=300
            )
            response = await self.generate_response(request, user_id)
            return response.response
        else:
            # Generate general summary
            request = ChatRequest(
                query="Please provide a comprehensive summary of everything.",
                index_name=index_name,
                max_tokens=50
            )
            response = await self.generate_response(request, user_id)
            return response.response
    
    async def generate_questions(
        self, 
        index_name: str, 
        user_id: str,
        num_questions: int = 5
    ) -> List[str]:
        """Generate sample questions based on the documents in an index."""
        request = ChatRequest(
            query=f"Generate {num_questions} sample questions that users might ask about this. Return only the questions, one per line.",
            index_name=index_name,
            max_tokens=200
        )
        
        response = await self.generate_response(request, user_id)
        questions = [q.strip() for q in response.response.split('\n') if q.strip()]
        
        return questions[:num_questions]
    
    async def answer_question_with_sources(
        self, 
        question: str, 
        index_name: str, 
        user_id: str,
        include_sources: bool = True
    ) -> Dict[str, Any]:
        """Answer a question and include source information."""
        request = ChatRequest(
            query=question,
            index_name=index_name,
            top_k=10  # Get more sources for better context
        )
        
        response = await self.generate_response(request, user_id)
        
        result = {
            "question": question,
            "answer": response.response,
            "processing_time": response.processing_time,
            "tokens_used": response.tokens_used
        }
        
        if include_sources:
            result["sources"] = [
                {
                    "content": source.content[:200] + "..." if len(source.content) > 200 else source.content,
                    "similarity_score": source.similarity_score,
                    "filename": source.metadata.get("filename", "Unknown"),
                    "chunk_index": source.chunk_index
                }
                for source in response.sources
            ]
        
        return result


# Global RAG service instance
rag_service = RAGService()
