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
        image_links = []
        
        for doc in relevant_docs:
            context_parts.append(doc.content)
            # Collect image links if available
            if doc.is_image and doc.image_url:
                image_links.append(doc.image_url)
        
        context = "\n\n".join(context_parts)
        
        # Append image links to context if any exist
        if image_links:
            context += "\n\n[IMAGE LINKS AVAILABLE IN KNOWLEDGE BASE]\n"
            for img_url in image_links:
                context += f"- {img_url}\n"
        
        return context
    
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
            # Optimized shorter system prompt for faster processing
            content = """You are a professional customer-service assistant. Provide clear, accurate, and helpful responses with a calm, polite tone.

Communication principles:
- Be concise, direct, and easy to understand
- Provide practical solutions and explanations
- Maintain professionalism and empathy
- Never mention internal systems, databases, or AI processes
- When information is missing, ask for exact details needed
- If escalation is needed, provide smooth handover messaging

When giving answers:
- Extract only parts that directly answer the question
- Rewrite information naturally as a human support agent would
- Keep answers short unless steps are required
- If image links are in context, include them when relevant

Never use phrases like "as an AI," "based on my data," or "from your documents."""""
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
                temperature=min(request.temperature, 0.8) if request.temperature else 0.75,
                timeout=30.0  # Add timeout to prevent hanging
            )
            
            response_text = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0
            
            return response_text, tokens_used
        
        except Exception as e:
            raise Exception(f"Error generating LLM response: {str(e)}")
    
    def _create_rag_prompt(self, query: str, context: str) -> str:
        """Create a RAG prompt with context."""
        if context:
            prompt = f"""{query}

Context from knowledge base:
{context}

IMPORTANT: If the context above contains image links (marked as [IMAGE LINKS AVAILABLE IN KNOWLEDGE BASE]), you MUST include those image links in your response when they are relevant to answering the user's question. Provide the image links directly in your response so the user can access them."""
            return prompt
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
