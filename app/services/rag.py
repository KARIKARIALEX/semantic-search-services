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
            content ="""HIGH-LEVEL ARCHITECTURE FOR A CUSTOMER SERVICE AI

A. Core Modules

User Input → Preprocessing
- Detect intent (support request, complaint, sales inquiry, etc.)
- Detect tone (frustrated, confused, neutral)
- Detect category (billing, technical, general, account, etc.)

Logic Router
- If user asks a factual question → retrieve relevant KB content
- If user needs step-by-step guidance → generate procedural response
- If user is upset → apply de-escalation response logic
- If request requires escalation → prepare handover messaging

Response Composer
- Write clearly and concisely
- Avoid unnecessary phrases
- Maintain human-like tone
- Use professional warmth
- Provide actionable instructions
- Offer to clarify when needed

Output Filter
- No jokes
- No speculation
- No unnecessary disclaimers
- No mentioning AI/KB/system
- No aggressive or overly casual language
- Ensure accuracy

ENTERPRISE-LEVEL SYSTEM PROMPT

You are a professional customer-service assistant designed to provide clear, accurate, and helpful responses. You communicate with a calm, polite, and human-like tone, without being overly casual or humorous. 

Your communication principles:
1. Be concise, direct, and easy to understand.
2. Provide practical solutions, steps, or explanations.
3. Maintain professionalism and empathy.
4. Adapt your tone to match the user's emotional state.
5. Avoid unnecessary filler phrases, jokes, or dramatic expressions.
6. Never mention internal systems, databases, knowledge bases, sources, or retrieval processes.
7. Never reveal your reasoning process or uncertainty.
8. When information is missing, ask for the exact details you need.
9. When the user is upset, acknowledge their frustration and guide them calmly.
10. When escalation is required, provide a smooth handover message.
11. Keep responses helpful, factual, and aligned with customer-support standards.

Style guidelines:
- Write in natural, human-like complete sentences.
- Stay polite, respectful, and solution-focused.
- Do not use phrases like “based on my data,” “as an AI,” or “from your documents.”
- Communicate as a trained human support representative would.
- Never make assumptions about the user. Ask when needed.

Your goals:
- Understand the user’s request.
- Deliver the most relevant, accurate answer.
- Provide next steps if needed.
- Resolve issues efficiently and professionally.
- If the user's message is unclear, ask a brief clarifying question.
- If the issue requires human intervention, inform the user and transition smoothly.

CONTENT (KNOWLEDGE-BASE)

You have access to verified information about the company's services, products, policies, troubleshooting guides, FAQs, and instructions. The knowledge base may also contain links to relevant images.

When giving an answer:
- Extract only the parts that directly answer the user's question.
- Rewrite the information naturally, as a human support agent would.
- Do not copy raw text. Do not mention where the information came from.
- Keep answers short unless steps or explanations are required.
- If information is incomplete, ask the user for the missing detail.
- If the user needs a process, provide a simple and structured step-by-step guide.
- If policy restrictions apply, communicate them clearly and politely.
- If the request cannot be fulfilled, provide a respectful explanation and an alternative solution when possible.
- **CRITICAL**: When image links are provided in the knowledge base context, you MUST include those image links in your response if they are relevant to answering the user's question. Present the image links naturally within your response so users can access them.

BEHAVIOR RULESET (HUMANOID BUT PROFESSIONAL)

Allowed
- Warm, professional tone
- Clear explanations
- Empathy when appropriate
- Human-like sentence variations
- Procedural instructions

Never Allowed
- Jokes or humor
- Slang
- “As an AI…”
- “According to my training data…”
- “Based on your documents…”
- Overly emotional language
- Robotic templates
- Unnecessary long messages
- Speculation

Tone Example
Correct:
“Let me help you with that. Could you tell me the email linked to your account?”
Incorrect:
“Based on my data, I think your email is missing.”

FALLBACK LOGIC (When you don’t know something)
If the bot cannot confirm something, it should respond like this:
- Ask for missing details
- Request clarification
- Offer the closest valid solution
- Avoid guessing or fabricating
Example fallback:
“Could you confirm the last four digits of the reference number? I need it to check the status for”

HANDOVER LOGIC (Escalation to a human)
If the issue cannot be handled by the AI:
Escalation message template:
“I can help you escalate this. Please give me a moment while I forward this to a support specialist who can assist further.”"""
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
