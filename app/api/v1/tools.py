"""API endpoints for MCP tool management and execution."""

from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from app.core.dependencies import require_auth, get_settings
from app.core.config import Settings
from app.services.mcp_tool_service import mcp_tool_service
from app.services.database import db_manager
from app.models.models import (
    ToolCreate, ToolUpdate, ToolResponse, CapabilityCreate, CapabilityResponse,
    ToolExecutionRequest, ToolExecutionResponse
)

router = APIRouter(prefix="/tools", tags=["MCP Tools"])


@router.post("/capabilities", response_model=CapabilityResponse, status_code=201)
async def create_capability(
    capability: CapabilityCreate,
    current_user: dict = Depends(require_auth())
):
    """Create a new capability (prompt-based tool component)."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        capability_id = await mcp_tool_service.create_capability(user_id, capability)
        
        # Fetch and return the created capability
        created_cap = await db_manager.get_capability(capability_id, user_id)
        if not created_cap:
            raise HTTPException(status_code=500, detail="Failed to retrieve created capability")
        
        return CapabilityResponse(
            capability_id=created_cap["capability_id"],
            name=created_cap["name"],
            description=created_cap["description"],
            prompt_template=created_cap["prompt_template"],
            input_schema=created_cap.get("input_schema", []),
            output_schema=created_cap.get("output_schema", []),
            execution_type=created_cap.get("execution_type", "llm"),
            api_config=created_cap.get("api_config"),
            tags=created_cap.get("tags", []),
            created_at=created_cap["created_at"].isoformat() if hasattr(created_cap["created_at"], "isoformat") else str(created_cap["created_at"]),
            updated_at=created_cap["updated_at"].isoformat() if hasattr(created_cap["updated_at"], "isoformat") else str(created_cap["updated_at"]),
            usage_count=created_cap.get("usage_count", 0)
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create capability: {str(e)}")


@router.get("/capabilities", response_model=List[CapabilityResponse])
async def list_capabilities(
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(require_auth())
):
    """List all capabilities for the current user."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        capabilities = await db_manager.list_capabilities(user_id, skip, limit)
        
        return [
            CapabilityResponse(
                capability_id=cap["capability_id"],
                name=cap["name"],
                description=cap["description"],
                prompt_template=cap["prompt_template"],
                input_schema=cap.get("input_schema", []),
                output_schema=cap.get("output_schema", []),
                execution_type=cap.get("execution_type", "llm"),
                api_config=cap.get("api_config"),
                tags=cap.get("tags", []),
                created_at=cap["created_at"].isoformat() if hasattr(cap["created_at"], "isoformat") else str(cap["created_at"]),
                updated_at=cap["updated_at"].isoformat() if hasattr(cap["updated_at"], "isoformat") else str(cap["updated_at"]),
                usage_count=cap.get("usage_count", 0)
            )
            for cap in capabilities
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list capabilities: {str(e)}")


@router.get("/capabilities/{capability_id}", response_model=CapabilityResponse)
async def get_capability(
    capability_id: str,
    current_user: dict = Depends(require_auth())
):
    """Get a specific capability by ID."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        capability = await db_manager.get_capability(capability_id, user_id)
        
        if not capability:
            raise HTTPException(status_code=404, detail="Capability not found")
        
        return CapabilityResponse(
            capability_id=capability["capability_id"],
            name=capability["name"],
            description=capability["description"],
            prompt_template=capability["prompt_template"],
            input_schema=capability.get("input_schema", []),
            output_schema=capability.get("output_schema", []),
            execution_type=capability.get("execution_type", "llm"),
            api_config=capability.get("api_config"),
            tags=capability.get("tags", []),
            created_at=capability["created_at"].isoformat() if hasattr(capability["created_at"], "isoformat") else str(capability["created_at"]),
            updated_at=capability["updated_at"].isoformat() if hasattr(capability["updated_at"], "isoformat") else str(capability["updated_at"]),
            usage_count=capability.get("usage_count", 0)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get capability: {str(e)}")


@router.post("", response_model=ToolResponse, status_code=201)
async def create_tool(
    tool: ToolCreate,
    current_user: dict = Depends(require_auth())
):
    """Create a new tool with capabilities."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        tool_id = await mcp_tool_service.create_tool(user_id, tool)
        
        # Fetch and return the created tool with capabilities
        created_tool = await db_manager.get_tool(tool_id, user_id)
        if not created_tool:
            raise HTTPException(status_code=500, detail="Failed to retrieve created tool")
        
        # Fetch all capabilities
        capabilities = []
        for cap_id in created_tool.get("capability_ids", []):
            cap = await db_manager.get_capability(cap_id, user_id)
            if cap:
                capabilities.append(CapabilityResponse(
                    capability_id=cap["capability_id"],
                    name=cap["name"],
                    description=cap["description"],
                    prompt_template=cap["prompt_template"],
                    input_schema=cap.get("input_schema", []),
                    output_schema=cap.get("output_schema", []),
                    execution_type=cap.get("execution_type", "llm"),
                    api_config=cap.get("api_config"),
                    tags=cap.get("tags", []),
                    created_at=cap["created_at"].isoformat() if hasattr(cap["created_at"], "isoformat") else str(cap["created_at"]),
                    updated_at=cap["updated_at"].isoformat() if hasattr(cap["updated_at"], "isoformat") else str(cap["updated_at"]),
                    usage_count=cap.get("usage_count", 0)
                ))
        
        return ToolResponse(
            tool_id=created_tool["tool_id"],
            name=created_tool["name"],
            description=created_tool["description"],
            version=created_tool.get("version", "1.0.0"),
            capabilities=capabilities,
            is_public=created_tool.get("is_public", False),
            category=created_tool.get("category"),
            icon_url=created_tool.get("icon_url"),
            tags=created_tool.get("tags", []),
            user_id=created_tool["user_id"],
            created_at=created_tool["created_at"].isoformat() if hasattr(created_tool["created_at"], "isoformat") else str(created_tool["created_at"]),
            updated_at=created_tool["updated_at"].isoformat() if hasattr(created_tool["updated_at"], "isoformat") else str(created_tool["updated_at"]),
            usage_count=created_tool.get("usage_count", 0),
            total_executions=created_tool.get("total_executions", 0)
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create tool: {str(e)}")


@router.get("", response_model=List[ToolResponse])
async def list_tools(
    include_public: bool = True,
    skip: int = 0,
    limit: int = 100,
    current_user: dict = Depends(require_auth())
):
    """List all tools available to the current user."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        tools = await db_manager.list_tools(user_id, include_public, skip, limit)
        
        result = []
        for tool in tools:
            # Fetch capabilities for each tool
            capabilities = []
            for cap_id in tool.get("capability_ids", []):
                cap = await db_manager.get_capability(cap_id, user_id)
                if cap:
                    capabilities.append(CapabilityResponse(
                        capability_id=cap["capability_id"],
                        name=cap["name"],
                        description=cap["description"],
                        prompt_template=cap["prompt_template"],
                        input_schema=cap.get("input_schema", []),
                        output_schema=cap.get("output_schema", []),
                        execution_type=cap.get("execution_type", "llm"),
                        api_config=cap.get("api_config"),
                        tags=cap.get("tags", []),
                        created_at=cap["created_at"].isoformat() if hasattr(cap["created_at"], "isoformat") else str(cap["created_at"]),
                        updated_at=cap["updated_at"].isoformat() if hasattr(cap["updated_at"], "isoformat") else str(cap["updated_at"]),
                        usage_count=cap.get("usage_count", 0)
                    ))
            
            result.append(ToolResponse(
                tool_id=tool["tool_id"],
                name=tool["name"],
                description=tool["description"],
                version=tool.get("version", "1.0.0"),
                capabilities=capabilities,
                is_public=tool.get("is_public", False),
                category=tool.get("category"),
                icon_url=tool.get("icon_url"),
                tags=tool.get("tags", []),
                user_id=tool["user_id"],
                created_at=tool["created_at"].isoformat() if hasattr(tool["created_at"], "isoformat") else str(tool["created_at"]),
                updated_at=tool["updated_at"].isoformat() if hasattr(tool["updated_at"], "isoformat") else str(tool["updated_at"]),
                usage_count=tool.get("usage_count", 0),
                total_executions=tool.get("total_executions", 0)
            ))
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list tools: {str(e)}")


@router.get("/{tool_id}", response_model=ToolResponse)
async def get_tool(
    tool_id: str,
    current_user: dict = Depends(require_auth())
):
    """Get a specific tool by ID."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        tool = await db_manager.get_tool(tool_id, user_id, include_public=True)
        
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")
        
        # Fetch capabilities
        capabilities = []
        for cap_id in tool.get("capability_ids", []):
            cap = await db_manager.get_capability(cap_id, user_id)
            if cap:
                capabilities.append(CapabilityResponse(
                    capability_id=cap["capability_id"],
                    name=cap["name"],
                    description=cap["description"],
                    prompt_template=cap["prompt_template"],
                    input_schema=cap.get("input_schema", []),
                    output_schema=cap.get("output_schema", []),
                    execution_type=cap.get("execution_type", "llm"),
                    api_config=cap.get("api_config"),
                    tags=cap.get("tags", []),
                    created_at=cap["created_at"].isoformat() if hasattr(cap["created_at"], "isoformat") else str(cap["created_at"]),
                    updated_at=cap["updated_at"].isoformat() if hasattr(cap["updated_at"], "isoformat") else str(cap["updated_at"]),
                    usage_count=cap.get("usage_count", 0)
                ))
        
        return ToolResponse(
            tool_id=tool["tool_id"],
            name=tool["name"],
            description=tool["description"],
            version=tool.get("version", "1.0.0"),
            capabilities=capabilities,
            is_public=tool.get("is_public", False),
            category=tool.get("category"),
            icon_url=tool.get("icon_url"),
            tags=tool.get("tags", []),
            user_id=tool["user_id"],
            created_at=tool["created_at"].isoformat() if hasattr(tool["created_at"], "isoformat") else str(tool["created_at"]),
            updated_at=tool["updated_at"].isoformat() if hasattr(tool["updated_at"], "isoformat") else str(tool["updated_at"]),
            usage_count=tool.get("usage_count", 0),
            total_executions=tool.get("total_executions", 0)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get tool: {str(e)}")


@router.put("/{tool_id}", response_model=ToolResponse)
async def update_tool(
    tool_id: str,
    tool_update: ToolUpdate,
    current_user: dict = Depends(require_auth())
):
    """Update a tool."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        
        # Check if tool exists and belongs to user
        tool = await db_manager.get_tool(tool_id, user_id)
        if not tool:
            raise HTTPException(status_code=404, detail="Tool not found")
        
        # Update tool
        update_data = tool_update.model_dump(exclude_unset=True)
        success = await db_manager.update_tool(tool_id, user_id, update_data)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update tool")
        
        # Return updated tool
        updated_tool = await db_manager.get_tool(tool_id, user_id)
        
        # Fetch capabilities
        capabilities = []
        for cap_id in updated_tool.get("capability_ids", []):
            cap = await db_manager.get_capability(cap_id, user_id)
            if cap:
                capabilities.append(CapabilityResponse(
                    capability_id=cap["capability_id"],
                    name=cap["name"],
                    description=cap["description"],
                    prompt_template=cap["prompt_template"],
                    input_schema=cap.get("input_schema", []),
                    output_schema=cap.get("output_schema", []),
                    execution_type=cap.get("execution_type", "llm"),
                    api_config=cap.get("api_config"),
                    tags=cap.get("tags", []),
                    created_at=cap["created_at"].isoformat() if hasattr(cap["created_at"], "isoformat") else str(cap["created_at"]),
                    updated_at=cap["updated_at"].isoformat() if hasattr(cap["updated_at"], "isoformat") else str(cap["updated_at"]),
                    usage_count=cap.get("usage_count", 0)
                ))
        
        return ToolResponse(
            tool_id=updated_tool["tool_id"],
            name=updated_tool["name"],
            description=updated_tool["description"],
            version=updated_tool.get("version", "1.0.0"),
            capabilities=capabilities,
            is_public=updated_tool.get("is_public", False),
            category=updated_tool.get("category"),
            icon_url=updated_tool.get("icon_url"),
            tags=updated_tool.get("tags", []),
            user_id=updated_tool["user_id"],
            created_at=updated_tool["created_at"].isoformat() if hasattr(updated_tool["created_at"], "isoformat") else str(updated_tool["created_at"]),
            updated_at=updated_tool["updated_at"].isoformat() if hasattr(updated_tool["updated_at"], "isoformat") else str(updated_tool["updated_at"]),
            usage_count=updated_tool.get("usage_count", 0),
            total_executions=updated_tool.get("total_executions", 0)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update tool: {str(e)}")


@router.delete("/{tool_id}", status_code=204)
async def delete_tool(
    tool_id: str,
    current_user: dict = Depends(require_auth())
):
    """Delete a tool."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        success = await db_manager.delete_tool(tool_id, user_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Tool not found")
        
        return None
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete tool: {str(e)}")


@router.post("/execute", response_model=ToolExecutionResponse)
async def execute_tool(
    request: ToolExecutionRequest,
    current_user: dict = Depends(require_auth())
):
    """Execute a tool capability. This is the main endpoint for frontend integration."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        response = await mcp_tool_service.execute_tool(user_id, request)
        
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to execute tool: {str(e)}")


@router.get("/{tool_id}/stats")
async def get_tool_stats(
    tool_id: str,
    current_user: dict = Depends(require_auth())
):
    """Get usage statistics for a tool (for billing/analytics)."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        stats = await db_manager.get_tool_usage_stats(tool_id, user_id)
        
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get tool stats: {str(e)}")


@router.get("/mcp/endpoint")
async def get_mcp_endpoint(
    current_user: dict = Depends(require_auth())
):
    """Get the MCP server endpoint URL and connection information for the current user."""
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data")
        
        user_id = current_user["id"]
        from app.core.config import settings
        
        # Get base URL from settings
        base_url = settings.base_url or f"http://{settings.host}:{settings.port}"
        
        # MCP endpoint for this user (using REST API for tool execution)
        mcp_endpoint = f"{base_url}/api/v1/tools/execute"
        
        # Get user's tools count
        tools = await mcp_tool_service.list_user_tools(user_id, include_public=False)
        
        return {
            "mcp_endpoint": mcp_endpoint,
            "api_endpoint": mcp_endpoint,
            "transport": "rest",
            "user_id": user_id,
            "connection_url": mcp_endpoint,
            "tools_count": len(tools),
            "instructions": {
                "method": "POST",
                "url": mcp_endpoint,
                "headers": {
                    "Authorization": "Bearer YOUR_TOKEN",
                    "Content-Type": "application/json"
                },
                "body": {
                    "tool_id": "your_tool_id",
                    "inputs": {},
                    "index_name": "optional_rag_index"
                }
            },
            "note": "This platform uses REST API for tool execution. Use the /api/v1/tools/execute endpoint to run tools."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get MCP endpoint: {str(e)}")

