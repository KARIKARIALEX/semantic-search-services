"""MCP Tool Service for managing and executing tools with capabilities."""

import time
import uuid
from typing import Dict, Any, Optional, List
from fastmcp import FastMCP
from openai import AsyncOpenAI
from app.core.config import settings
from app.services.database import db_manager
from app.services.rag import rag_service
from app.models.models import (
    ToolExecutionRequest, ToolExecutionResponse,
    CapabilityCreate, ToolCreate
)


class MCPToolService:
    """Service for managing MCP tools and capabilities."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.mcp_servers: Dict[str, FastMCP] = {}  # user_id -> MCP server instance
    
    async def create_capability(self, user_id: str, capability: CapabilityCreate) -> str:
        """Create a new capability."""
        capability_data = capability.model_dump()
        capability_id = await db_manager.create_capability(user_id, capability_data)
        return capability_id
    
    async def create_tool(self, user_id: str, tool: ToolCreate) -> str:
        """Create a new tool with capabilities."""
        # Verify all capabilities exist and belong to user
        capabilities = []
        for cap_id in tool.capabilities:
            cap = await db_manager.get_capability(cap_id, user_id)
            if not cap:
                raise ValueError(f"Capability {cap_id} not found or doesn't belong to user")
            capabilities.append(cap)
        
        tool_data = {
            **tool.model_dump(),
            "capability_ids": tool.capabilities
        }
        tool_id = await db_manager.create_tool(user_id, tool_data)
        
        # Register tool with MCP server for this user
        await self._register_tool_with_mcp(user_id, tool_id)
        
        return tool_id
    
    async def _register_tool_with_mcp(self, user_id: str, tool_id: str):
        """Register a tool with the user's MCP server."""
        if user_id not in self.mcp_servers:
            self.mcp_servers[user_id] = FastMCP(f"Tool Server - {user_id}")
        
        tool = await db_manager.get_tool(tool_id, user_id)
        if not tool:
            return
        
        mcp = self.mcp_servers[user_id]
        
        # Register each capability as an MCP tool
        for cap_id in tool.get("capability_ids", []):
            capability = await db_manager.get_capability(cap_id, user_id)
            if not capability:
                continue
            
            # Create a dynamic tool function
            async def create_tool_function(cap):
                async def tool_func(**kwargs):
                    return await self._execute_capability(
                        user_id, tool_id, cap["capability_id"], kwargs, None
                    )
                return tool_func
            
            tool_func = await create_tool_function(capability)
            
            # Register with MCP
            mcp.tool()(tool_func)
    
    async def execute_tool(
        self, 
        user_id: str, 
        request: ToolExecutionRequest,
        rag_context: Optional[str] = None
    ) -> ToolExecutionResponse:
        """Execute a tool capability."""
        start_time = time.time()
        execution_id = str(uuid.uuid4())
        
        try:
            # Get tool
            tool = await db_manager.get_tool(request.tool_id, user_id, include_public=True)
            if not tool:
                raise ValueError(f"Tool {request.tool_id} not found")
            
            # Determine which capability to execute
            capability = None
            if request.capability_name:
                # Find capability by name
                for cap_id in tool.get("capability_ids", []):
                    cap = await db_manager.get_capability(cap_id, user_id)
                    if cap and cap.get("name") == request.capability_name:
                        capability = cap
                        break
            else:
                # Auto-select first capability or use LLM to select
                if tool.get("capability_ids"):
                    capability = await db_manager.get_capability(tool["capability_ids"][0], user_id)
            
            if not capability:
                raise ValueError("No capability found to execute")
            
            # Get RAG context if index_name provided
            if request.index_name and not rag_context:
                from app.models.models import ChatRequest
                chat_request = ChatRequest(
                    query=request.inputs.get('query', ''),
                    index_name=request.index_name,
                    top_k=5,
                    max_tokens=500,
                    temperature=0.1
                )
                rag_response = await rag_service.generate_response(chat_request, user_id)
                rag_context = "\n".join([source.content for source in rag_response.sources[:3]])
            
            # Execute capability
            output, tokens_used = await self._execute_capability(
                user_id,
                request.tool_id,
                capability["capability_id"],
                request.inputs,
                rag_context
            )
            
            execution_time = time.time() - start_time
            
            # Record execution for billing/analytics
            await db_manager.record_tool_execution({
                "execution_id": execution_id,
                "user_id": user_id,
                "tool_id": request.tool_id,
                "capability_id": capability["capability_id"],
                "capability_name": capability.get("name"),
                "inputs": request.inputs,
                "output": output,
                "execution_time": execution_time,
                "tokens_used": tokens_used,
                "success": True
            })
            
            return ToolExecutionResponse(
                execution_id=execution_id,
                tool_id=request.tool_id,
                capability_name=capability.get("name"),
                inputs=request.inputs,
                output=output,
                execution_time=execution_time,
                tokens_used=tokens_used,
                success=True,
                error=None,
                timestamp=time.strftime("%Y-%m-%dT%H:%M:%S")
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # Record failed execution
            await db_manager.record_tool_execution({
                "execution_id": execution_id,
                "user_id": user_id,
                "tool_id": request.tool_id if 'request' in locals() else None,
                "inputs": request.inputs if 'request' in locals() else {},
                "execution_time": execution_time,
                "success": False,
                "error": str(e)
            })
            
            return ToolExecutionResponse(
                execution_id=execution_id,
                tool_id=request.tool_id if 'request' in locals() else "",
                capability_name="",
                inputs=request.inputs if 'request' in locals() else {},
                output={},
                execution_time=execution_time,
                tokens_used=None,
                success=False,
                error=str(e),
                timestamp=time.strftime("%Y-%m-%dT%H:%M:%S")
            )
    
    async def _execute_capability(
        self,
        user_id: str,
        tool_id: str,
        capability_id: str,
        inputs: Dict[str, Any],
        context: Optional[str]
    ) -> tuple[Dict[str, Any], int]:
        """Execute a capability and return output with token usage."""
        capability = await db_manager.get_capability(capability_id, user_id)
        if not capability:
            raise ValueError(f"Capability {capability_id} not found")
        
        execution_type = capability.get("execution_type", "llm")
        prompt_template = capability.get("prompt_template", "")
        
        # Format prompt with inputs
        try:
            formatted_prompt = prompt_template.format(**inputs)
        except KeyError as e:
            raise ValueError(f"Missing required input: {e}")
        
        # Add context if available
        if context:
            formatted_prompt = f"{formatted_prompt}\n\nContext:\n{context}"
        
        if execution_type == "llm" or execution_type == "hybrid":
            # Execute via LLM
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are executing the capability: {capability.get('name')}. {capability.get('description', '')}"
                    },
                    {
                        "role": "user",
                        "content": formatted_prompt
                    }
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            response_text = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0
            
            # Try to parse as JSON if output schema suggests structured data
            import json
            try:
                output = json.loads(response_text)
            except:
                output = {"result": response_text}
            
            return output, tokens_used
        
        elif execution_type == "api_call":
            # Execute API call
            api_config = capability.get("api_config", {})
            if not api_config:
                raise ValueError("API configuration required for api_call execution type")
            
            import httpx
            async with httpx.AsyncClient() as client:
                method = api_config.get("method", "GET").upper()
                url = api_config.get("url", "")
                headers = api_config.get("headers", {})
                params = api_config.get("params", {})
                
                # Merge inputs into params/body
                if method == "GET":
                    params.update(inputs)
                else:
                    body = inputs
                
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params if method == "GET" else None,
                    json=body if method != "GET" else None
                )
                response.raise_for_status()
                output = response.json()
            
            return output, 0  # API calls don't use tokens
        
        else:
            raise ValueError(f"Unsupported execution type: {execution_type}")
    
    def get_mcp_server(self, user_id: str) -> Optional[FastMCP]:
        """Get the MCP server instance for a user."""
        return self.mcp_servers.get(user_id)
    
    async def list_user_tools(self, user_id: str, include_public: bool = True) -> List[Dict[str, Any]]:
        """List all tools available to a user."""
        return await db_manager.list_tools(user_id, include_public)
    
    async def list_user_capabilities(self, user_id: str) -> List[Dict[str, Any]]:
        """List all capabilities for a user."""
        return await db_manager.list_capabilities(user_id)


# Global MCP tool service instance
mcp_tool_service = MCPToolService()

