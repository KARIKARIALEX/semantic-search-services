"""Database operations for the RAG system."""

import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo import ASCENDING, DESCENDING
import numpy as np
from app.core.config import settings
from app.models.models import IndexResponse, SimilarityResult


def _ensure_string_timestamp(timestamp) -> str:
    """Convert datetime to ISO string if needed."""
    if isinstance(timestamp, datetime):
        return timestamp.isoformat()
    return str(timestamp)


class DatabaseManager:
    """Manages MongoDB operations for the RAG system."""
    
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.database: Optional[AsyncIOMotorDatabase] = None
        self._collections: Dict[str, AsyncIOMotorCollection] = {}
    
    @property
    def db(self) -> Optional[AsyncIOMotorDatabase]:
        """Alias for database property for backward compatibility."""
        return self.database
    
    async def connect(self):
        """Connect to MongoDB."""
        try:
            # Normalize URI (strip accidental quotes from .env)
            raw_uri = settings.mongodb_url or ""
            uri = raw_uri.strip()
            if (len(uri) >= 2) and ((uri[0] == '"' and uri[-1] == '"') or (uri[0] == "'" and uri[-1] == "'")):
                uri = uri[1:-1]

            # Basic validation
            if not (uri.startswith("mongodb://") or uri.startswith("mongodb+srv://")):
                raise ValueError("Invalid MongoDB URI. It must start with 'mongodb://' or 'mongodb+srv://'")

            # Handle MongoDB Atlas connection with ServerApi
            if uri.startswith("mongodb+srv://"):
                from pymongo.server_api import ServerApi
                self.client = AsyncIOMotorClient(uri, server_api=ServerApi('1'))
            else:
                self.client = AsyncIOMotorClient(uri)
            
            self.database = self.client[settings.mongodb_database]
            
            # Test connection
            await self.client.admin.command('ping')
            print(f"Connected to MongoDB: {settings.mongodb_database}")
            
        except Exception as e:
            print(f"Failed to connect to MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from MongoDB."""
        if self.client:
            self.client.close()
            print("Disconnected from MongoDB")
    
    def get_collection(self, index_name: str, user_id: str = None) -> AsyncIOMotorCollection:
        """Get or create a collection for an index."""
        # Create user-specific collection name
        if user_id:
            collection_name = f"user_{user_id}_index_{index_name}"
        else:
            collection_name = f"index_{index_name}"
        
        cache_key = f"{user_id}_{index_name}" if user_id else index_name
        
        if cache_key not in self._collections:
            self._collections[cache_key] = self.database[collection_name]
            
            # Create indexes for efficient querying
            asyncio.create_task(self._create_indexes(index_name, user_id))
        
        return self._collections[cache_key]
    
    async def _create_indexes(self, index_name: str, user_id: str = None):
        """Create necessary indexes for the collection."""
        collection = self.get_collection(index_name, user_id)
        
        # Create text index for content search
        await collection.create_index([("content", "text")])
        
        # Create index for metadata fields
        await collection.create_index([("metadata.filename", ASCENDING)])
        await collection.create_index([("metadata.upload_date", DESCENDING)])
        await collection.create_index([("chunk_index", ASCENDING)])
        
        # Create index for vector similarity (if using MongoDB Atlas Vector Search)
        # await collection.create_index([("embedding", "vectorSearch")])
    
    async def create_index(self, index_name: str, user_id: str, description: Optional[str] = None) -> IndexResponse:
        """Create a new index for a specific user."""
        collection = self.get_collection(index_name, user_id)
        
        # Check if index already exists for this user
        existing_count = await collection.count_documents({})
        
        if existing_count > 0:
            raise ValueError(f"Index '{index_name}' already exists with {existing_count} documents")
        
        # Create index metadata document
        index_metadata = {
            "index_name": index_name,
            "user_id": user_id,
            "description": description,
            "created_at": datetime.utcnow().isoformat(),
            "document_count": 0,
            "vector_dimension": settings.vector_dimension,
            "chunk_size": settings.chunk_size,
            "chunk_overlap": settings.chunk_overlap
        }
        
        await collection.insert_one({
            "_id": "index_metadata",
            **index_metadata
        })
        
        return IndexResponse(
            index_name=index_name,
            created_at=index_metadata["created_at"],
            document_count=0,
            description=description
        )
    
    async def get_index_info(self, index_name: str, user_id: str) -> Optional[IndexResponse]:
        """Get information about an index for a specific user."""
        collection = self.get_collection(index_name, user_id)
        
        metadata = await collection.find_one({"_id": "index_metadata"})
        if not metadata:
            return None
        
        document_count = await collection.count_documents({"content": {"$exists": True}})
        
        return IndexResponse(
            index_name=metadata["index_name"],
            created_at=_ensure_string_timestamp(metadata["created_at"]),
            document_count=document_count,
            description=metadata.get("description")
        )
    
    async def list_indexes(self, user_id: str) -> List[IndexResponse]:
        """List all available indexes for a specific user."""
        indexes = []
        
        # Get all collections in the database
        collections = await self.database.list_collection_names()
        
        # Filter collections for this specific user
        user_collections = [col for col in collections if col.startswith(f"user_{user_id}_index_")]
        
        for collection_name in user_collections:
            index_name = collection_name.replace(f"user_{user_id}_index_", "", 1)
            index_info = await self.get_index_info(index_name, user_id)
            if index_info:
                indexes.append(index_info)
        
        return indexes
    
    async def delete_index(self, index_name: str, user_id: str) -> bool:
        """Delete an index and all its documents for a specific user."""
        collection = self.get_collection(index_name, user_id)
        
        # Drop the entire collection
        await collection.drop()
        
        # Remove from cached collections
        cache_key = f"{user_id}_{index_name}"
        if cache_key in self._collections:
            del self._collections[cache_key]
        
        return True
    
    async def insert_document_chunks(
        self, 
        index_name: str, 
        user_id: str,
        filename: str, 
        chunks: List[Dict[str, Any]]
    ) -> int:
        """Insert document chunks into the index for a specific user."""
        collection = self.get_collection(index_name, user_id)
        
        # Prepare documents for insertion
        documents = []
        for i, chunk in enumerate(chunks):
            doc = {
                "content": chunk["content"],
                "embedding": chunk.get("embedding"),
                "metadata": {
                    "filename": filename,
                    "upload_date": datetime.utcnow().isoformat(),
                    "chunk_size": len(chunk["content"]),
                    **chunk.get("metadata", {})
                },
                "chunk_index": i,
                "total_chunks": len(chunks)
            }
            documents.append(doc)
        
        # Insert documents
        result = await collection.insert_many(documents)
        
        # Update index metadata
        await collection.update_one(
            {"_id": "index_metadata"},
            {"$inc": {"document_count": len(documents)}}
        )
        
        return len(result.inserted_ids)
    
    async def search_similar_chunks(
        self, 
        index_name: str, 
        user_id: str,
        query_embedding: List[float], 
        top_k: int = 5,
        threshold: Optional[float] = None
    ) -> List[SimilarityResult]:
        """Search for similar chunks using vector similarity for a specific user."""
        collection = self.get_collection(index_name, user_id)
        
        # Get all documents with embeddings
        cursor = collection.find({"embedding": {"$exists": True}})
        documents = await cursor.to_list(length=None)
        
        if not documents:
            return []
        
        # Calculate similarities
        similarities = []
        query_vector = np.array(query_embedding)
        
        for doc in documents:
            if "embedding" in doc and doc["embedding"]:
                doc_vector = np.array(doc["embedding"])
                
                # Calculate cosine similarity
                similarity = np.dot(query_vector, doc_vector) / (
                    np.linalg.norm(query_vector) * np.linalg.norm(doc_vector)
                )
                
                if threshold is None or similarity >= threshold:
                    similarities.append({
                        "content": doc["content"],
                        "similarity_score": float(similarity),
                        "metadata": doc["metadata"],
                        "chunk_index": doc["chunk_index"],
                        "image_url": doc.get("image_url"),
                        "is_image": doc.get("is_image", False)
                    })
        
        # Sort by similarity score and return top_k
        similarities.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        return [SimilarityResult(**sim) for sim in similarities[:top_k]]
    
    async def search_text(
        self, 
        index_name: str, 
        user_id: str,
        query: str, 
        top_k: int = 5
    ) -> List[SimilarityResult]:
        """Search for chunks using text search for a specific user."""
        collection = self.get_collection(index_name, user_id)
        
        # Perform text search
        cursor = collection.find(
            {"$text": {"$search": query}},
            {"score": {"$meta": "textScore"}}
        ).sort([("score", {"$meta": "textScore"})]).limit(top_k)
        
        documents = await cursor.to_list(length=top_k)
        
        results = []
        for doc in documents:
            results.append(SimilarityResult(
                content=doc["content"],
                similarity_score=doc.get("score", 0.0),
                metadata=doc["metadata"],
                chunk_index=doc["chunk_index"]
            ))
        
        return results
    
    async def get_document_stats(self, index_name: str, user_id: str) -> Dict[str, Any]:
        """Get statistics about documents in an index for a specific user."""
        collection = self.get_collection(index_name, user_id)
        
        # Count documents
        total_docs = await collection.count_documents({"content": {"$exists": True}})
        
        # Count documents with embeddings
        embedded_docs = await collection.count_documents({"embedding": {"$exists": True}})
        
        # Get unique filenames
        pipeline = [
            {"$group": {"_id": "$metadata.filename"}},
            {"$count": "unique_files"}
        ]
        result = await collection.aggregate(pipeline).to_list(1)
        unique_files = result[0]["unique_files"] if result else 0
        
        # Get average chunk size
        pipeline = [
            {"$group": {"_id": None, "avg_size": {"$avg": "$metadata.chunk_size"}}}
        ]
        result = await collection.aggregate(pipeline).to_list(1)
        avg_chunk_size = result[0]["avg_size"] if result else 0
        
        return {
            "total_documents": total_docs,
            "embedded_documents": embedded_docs,
            "unique_files": unique_files,
            "average_chunk_size": avg_chunk_size,
            "vectorization_percentage": (embedded_docs / total_docs * 100) if total_docs > 0 else 0
        }


    # Tool and Capability Management Methods
    def get_tools_collection(self) -> AsyncIOMotorCollection:
        """Get the tools collection."""
        return self.database["tools"]
    
    def get_capabilities_collection(self) -> AsyncIOMotorCollection:
        """Get the capabilities collection."""
        return self.database["capabilities"]
    
    def get_tool_executions_collection(self) -> AsyncIOMotorCollection:
        """Get the tool executions collection (for usage tracking)."""
        return self.database["tool_executions"]
    
    async def create_capability(self, user_id: str, capability_data: Dict[str, Any]) -> str:
        """Create a new capability."""
        collection = self.get_capabilities_collection()
        
        # Convert Pydantic models to dicts if needed
        capability_dict = capability_data.copy()
        if "input_schema" in capability_dict:
            capability_dict["input_schema"] = [
                item if isinstance(item, dict) else item.model_dump() 
                for item in capability_dict["input_schema"]
            ]
        if "output_schema" in capability_dict:
            capability_dict["output_schema"] = [
                item if isinstance(item, dict) else item.model_dump() 
                for item in capability_dict["output_schema"]
            ]
        
        capability_doc = {
            "user_id": user_id,
            **capability_dict,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "usage_count": 0
        }
        
        result = await collection.insert_one(capability_doc)
        return str(result.inserted_id)
    
    async def get_capability(self, capability_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get a capability by ID."""
        collection = self.get_capabilities_collection()
        query = {"_id": capability_id}
        if user_id:
            query["user_id"] = user_id
        
        capability = await collection.find_one(query)
        if capability:
            capability["capability_id"] = str(capability["_id"])
            capability["_id"] = str(capability["_id"])
        return capability
    
    async def list_capabilities(self, user_id: str, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """List all capabilities for a user."""
        collection = self.get_capabilities_collection()
        cursor = collection.find({"user_id": user_id}).skip(skip).limit(limit).sort("created_at", DESCENDING)
        capabilities = await cursor.to_list(length=limit)
        
        for cap in capabilities:
            cap["capability_id"] = str(cap["_id"])
            cap["_id"] = str(cap["_id"])
        
        return capabilities
    
    async def create_tool(self, user_id: str, tool_data: Dict[str, Any]) -> str:
        """Create a new tool."""
        collection = self.get_tools_collection()
        
        tool_doc = {
            "user_id": user_id,
            **tool_data,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "usage_count": 0,
            "total_executions": 0
        }
        
        result = await collection.insert_one(tool_doc)
        return str(result.inserted_id)
    
    async def get_tool(self, tool_id: str, user_id: Optional[str] = None, include_public: bool = False) -> Optional[Dict[str, Any]]:
        """Get a tool by ID."""
        collection = self.get_tools_collection()
        query = {"_id": tool_id}
        
        if not include_public:
            if user_id:
                query["user_id"] = user_id
        else:
            # Include public tools or user's own tools
            query = {
                "$or": [
                    {"_id": tool_id, "user_id": user_id},
                    {"_id": tool_id, "is_public": True}
                ]
            }
        
        tool = await collection.find_one(query)
        if tool:
            tool["tool_id"] = str(tool["_id"])
            tool["_id"] = str(tool["_id"])
        return tool
    
    async def list_tools(self, user_id: Optional[str] = None, include_public: bool = True, 
                        skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """List tools (user's tools and optionally public tools)."""
        collection = self.get_tools_collection()
        
        if user_id and include_public:
            query = {
                "$or": [
                    {"user_id": user_id},
                    {"is_public": True}
                ]
            }
        elif user_id:
            query = {"user_id": user_id}
        elif include_public:
            query = {"is_public": True}
        else:
            return []
        
        cursor = collection.find(query).skip(skip).limit(limit).sort("created_at", DESCENDING)
        tools = await cursor.to_list(length=limit)
        
        for tool in tools:
            tool["tool_id"] = str(tool["_id"])
            tool["_id"] = str(tool["_id"])
        
        return tools
    
    async def update_tool(self, tool_id: str, user_id: str, update_data: Dict[str, Any]) -> bool:
        """Update a tool."""
        collection = self.get_tools_collection()
        update_data["updated_at"] = datetime.utcnow()
        
        result = await collection.update_one(
            {"_id": tool_id, "user_id": user_id},
            {"$set": update_data}
        )
        return result.modified_count > 0
    
    async def delete_tool(self, tool_id: str, user_id: str) -> bool:
        """Delete a tool."""
        collection = self.get_tools_collection()
        result = await collection.delete_one({"_id": tool_id, "user_id": user_id})
        return result.deleted_count > 0
    
    async def record_tool_execution(self, execution_data: Dict[str, Any]) -> str:
        """Record a tool execution for usage tracking and billing."""
        collection = self.get_tool_executions_collection()
        
        execution_doc = {
            **execution_data,
            "timestamp": datetime.utcnow()
        }
        
        result = await collection.insert_one(execution_doc)
        
        # Update tool usage count
        tools_collection = self.get_tools_collection()
        await tools_collection.update_one(
            {"_id": execution_data["tool_id"]},
            {"$inc": {"usage_count": 1, "total_executions": 1}}
        )
        
        # Update capability usage count
        if "capability_id" in execution_data:
            capabilities_collection = self.get_capabilities_collection()
            await capabilities_collection.update_one(
                {"_id": execution_data["capability_id"]},
                {"$inc": {"usage_count": 1}}
            )
        
        return str(result.inserted_id)
    
    async def get_tool_usage_stats(self, tool_id: str, user_id: Optional[str] = None, 
                                   start_date: Optional[datetime] = None, 
                                   end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """Get usage statistics for a tool."""
        collection = self.get_tool_executions_collection()
        
        query = {"tool_id": tool_id}
        if user_id:
            query["user_id"] = user_id
        if start_date:
            query["timestamp"] = {"$gte": start_date}
        if end_date:
            if "timestamp" in query:
                query["timestamp"]["$lte"] = end_date
            else:
                query["timestamp"] = {"$lte": end_date}
        
        total_executions = await collection.count_documents(query)
        
        # Get execution times
        pipeline = [
            {"$match": query},
            {"$group": {
                "_id": None,
                "avg_execution_time": {"$avg": "$execution_time"},
                "total_tokens": {"$sum": "$tokens_used"}
            }}
        ]
        stats = await collection.aggregate(pipeline).to_list(1)
        
        return {
            "total_executions": total_executions,
            "avg_execution_time": stats[0]["avg_execution_time"] if stats else 0,
            "total_tokens": stats[0]["total_tokens"] if stats else 0
        }


# Global database manager instance
db_manager = DatabaseManager()
