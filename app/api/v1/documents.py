"""Document processing endpoints."""

import time
from datetime import datetime
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, BackgroundTasks

from app.core.dependencies import get_settings, verify_mongodb_connection, verify_openai_key, require_auth
from app.core.config import Settings
from app.services.database import db_manager
from app.services.file_parser import file_parser
from app.services.embeddings import embedding_service
from app.services.faiss_index import faiss_manager
from app.models.models import DocumentUpload, VectorizeRequest, VectorizeResponse, TextVectorizeRequest, TextVectorizeResponse


router = APIRouter(prefix="/documents", tags=["Document Processing"])


@router.post("/upload/{index_name}", response_model=DocumentUpload)
async def upload_file(
    index_name: str,
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = Depends(require_auth())
):
    """Upload and process a file."""
    try:
        start_time = time.time()
        
        # Check if index exists for this user
        index_info = await db_manager.get_index_info(index_name, current_user["id"])
        if not index_info:
            raise HTTPException(status_code=404, detail=f"Index '{index_name}' not found")
        
        # Parse the file
        # Temporary workaround: Check if it's an Excel file and allow it
        file_extension = file.filename.lower().split('.')[-1] if '.' in file.filename else ''
        if file_extension in ['xlsx', 'xls', 'csv']:
            # Temporarily add these types to allowed types for this request
            original_allowed_types = file_parser.allowed_types.copy()
            file_parser.allowed_types.extend(['xlsx', 'xls', 'csv'])
            try:
                chunks = await file_parser.parse_file(file, index_name, current_user["id"])
            finally:
                # Restore original allowed types
                file_parser.allowed_types = original_allowed_types
        else:
            chunks = await file_parser.parse_file(file, index_name, current_user["id"])
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No content extracted from file")
        
        # Vectorize chunks
        vectorized_chunks = await embedding_service.vectorize_chunks(chunks)
        
        # Store in database
        chunks_inserted = await db_manager.insert_document_chunks(
            index_name=index_name,
            user_id=current_user["id"],
            filename=file.filename,
            chunks=vectorized_chunks
        )

        # Add to FAISS index (optional - don't fail upload if this fails)
        try:
            embeddings = [c["embedding"] for c in vectorized_chunks if c.get("embedding")]
            metas = [
                {
                    "content": c["content"],
                    "metadata": c.get("metadata", {}),
                    "chunk_index": c.get("chunk_index", 0),
                    "image_url": c.get("image_url"),
                    "is_image": c.get("is_image", False)
                }
                for c in vectorized_chunks if c.get("embedding")
            ]
            if embeddings:
                faiss_manager.add(index_name, embeddings, metas, current_user["id"])
                faiss_manager.save(index_name, current_user["id"])
        except Exception as e:
            print(f"FAISS add warning: {e}")
        
        processing_time = time.time() - start_time
        
        return DocumentUpload(
            filename=file.filename,
            index_name=index_name,
            chunks_created=chunks_inserted,
            processing_time=processing_time,
            file_size=file.size or 0
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vectorize/{index_name}", response_model=VectorizeResponse)
async def vectorize_index(
    index_name: str,
    request: VectorizeRequest,
    background_tasks: BackgroundTasks = None,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = Depends(require_auth())
):
    """Vectorize documents in an index."""
    try:
        start_time = time.time()
        
        # Check if index exists for this user
        index_info = await db_manager.get_index_info(index_name, current_user["id"])
        if not index_info:
            raise HTTPException(status_code=404, detail=f"Index '{index_name}' not found")
        
        # Get documents without embeddings
        collection = db_manager.get_collection(index_name, current_user["id"])
        documents = await collection.find({"embedding": {"$exists": False}}).to_list(length=None)
        
        if not documents:
            return VectorizeResponse(
                index_name=index_name,
                documents_processed=0,
                vectors_created=0,
                processing_time=time.time() - start_time
            )
        
        # Vectorize documents
        texts = [doc["content"] for doc in documents]
        embeddings = await embedding_service.get_embeddings_batch(texts)
        
        # Update documents with embeddings
        vectors_created = 0
        for i, doc in enumerate(documents):
            if i < len(embeddings):
                await collection.update_one(
                    {"_id": doc["_id"]},
                    {"$set": {"embedding": embeddings[i]}}
                )
                vectors_created += 1

        # Rebuild FAISS index from all embedded docs for this index (optional)
        try:
            embedded_docs = await collection.find({"embedding": {"$exists": True}}).to_list(length=None)
            all_embeddings = [d["embedding"] for d in embedded_docs]
            metas = [
                {
                    "content": d["content"],
                    "metadata": d.get("metadata", {}),
                    "chunk_index": d.get("chunk_index", 0)
                }
                for d in embedded_docs
            ]
            if all_embeddings:
                faiss_manager.rebuild_from(index_name, all_embeddings, metas, user_id=current_user["id"])
        except Exception as e:
            print(f"FAISS rebuild warning: {e}")
        
        processing_time = time.time() - start_time
        
        return VectorizeResponse(
            index_name=index_name,
            documents_processed=len(documents),
            vectors_created=vectors_created,
            processing_time=processing_time
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vectorize-text/{index_name}", response_model=TextVectorizeResponse)
async def vectorize_text(
    index_name: str,
    request: TextVectorizeRequest,
    background_tasks: BackgroundTasks = None,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    __: None = Depends(verify_openai_key),
    current_user: dict = Depends(require_auth())
):
    """Vectorize and store text content directly."""
    try:
        start_time = time.time()
        
        # Check if index exists for this user
        index_info = await db_manager.get_index_info(index_name, current_user["id"])
        if not index_info:
            raise HTTPException(status_code=404, detail=f"Index '{index_name}' not found")
        
        # Use custom chunk parameters if provided, otherwise use defaults
        chunk_size = request.chunk_size or settings.chunk_size
        chunk_overlap = request.chunk_overlap or settings.chunk_overlap
        
        # Parse and chunk the text
        chunks = file_parser.parse_text(
            text=request.text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            metadata=request.metadata
        )
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No content extracted from text")
        
        # Get embeddings for all chunks
        texts = [chunk["content"] for chunk in chunks]
        embeddings = await embedding_service.get_embeddings_batch(texts)
        
        # Prepare documents for insertion
        documents = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            doc = {
                "content": chunk["content"],
                "embedding": embedding,
                "metadata": {
                    "source": "text_input",
                    "upload_date": datetime.utcnow().isoformat(),
                    "chunk_size": len(chunk["content"]),
                    **chunk.get("metadata", {}),
                    **request.metadata
                },
                "chunk_index": i,
                "total_chunks": len(chunks)
            }
            documents.append(doc)
        
        # Insert documents into database
        collection = db_manager.get_collection(index_name, current_user["id"])
        result = await collection.insert_many(documents)
        
        # Update FAISS index
        try:
            faiss_manager.add_to_index(index_name, embeddings, chunks, current_user["id"])
        except Exception as e:
            print(f"Warning: Failed to update FAISS index: {e}")
        
        # Update document count in metadata
        await collection.update_one(
            {"_id": "index_metadata"},
            {"$inc": {"document_count": len(documents)}}
        )
        
        processing_time = time.time() - start_time
        
        return TextVectorizeResponse(
            index_name=index_name,
            text_preview=request.text[:200] + "..." if len(request.text) > 200 else request.text,
            chunks_created=len(chunks),
            vectors_created=len(embeddings),
            processing_time=processing_time
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
