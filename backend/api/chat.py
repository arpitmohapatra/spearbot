from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional, Dict
import logging

from models.chat import ChatRequest, ChatResponse, ConversationHistory, ConversationSummary
from models.base import BaseResponse, ErrorResponse
from services.chat_service import ChatService
from services.config_service import ConfigService
from exceptions.base import ValidationError, ExternalServiceError, NotFoundError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

# Dependency to get chat service
async def get_chat_service() -> ChatService:
    config_service = ConfigService()
    return ChatService(config_service)


@router.post("/ask", response_model=ChatResponse)
async def ask_mode_chat(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Handle Ask mode chat - direct conversation with LLM
    """
    try:
        # Validate request
        if request.mode != "ask":
            raise HTTPException(
                status_code=400,
                detail="Invalid mode for Ask endpoint. Expected 'ask'."
            )
        
        response = await chat_service.ask_mode_chat(
            message=request.message,
            conversation_id=request.conversation_id,
            context=request.context
        )
        
        return response
        
    except ValidationError as e:
        logger.warning(f"Validation error in ask mode chat: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except ExternalServiceError as e:
        logger.error(f"External service error in ask mode chat: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error in ask mode chat: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        await chat_service.close()


@router.get("/conversations", response_model=List[ConversationSummary])
async def list_conversations(
    mode: Optional[str] = Query(None, description="Filter by mode (ask, rag, agent)"),
    limit: int = Query(50, ge=1, le=100, description="Number of conversations to return"),
    offset: int = Query(0, ge=0, description="Number of conversations to skip"),
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    List conversations with optional filtering
    """
    try:
        # Validate mode if provided
        if mode and mode not in ["ask", "rag", "agent"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid mode. Must be one of: ask, rag, agent"
            )
        
        conversations = await chat_service.list_conversations(
            mode=mode,
            limit=limit,
            offset=offset
        )
        
        return conversations
        
    except ExternalServiceError as e:
        logger.error(f"External service error listing conversations: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error listing conversations: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        await chat_service.close()


@router.get("/conversations/{conversation_id}", response_model=ConversationHistory)
async def get_conversation_history(
    conversation_id: str,
    mode: str = Query(..., description="Conversation mode (ask, rag, agent)"),
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Get conversation history by ID
    """
    try:
        # Validate mode
        if mode not in ["ask", "rag", "agent"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid mode. Must be one of: ask, rag, agent"
            )
        
        history = await chat_service.get_conversation_history(
            conversation_id=conversation_id,
            mode=mode
        )
        
        return history
        
    except NotFoundError as e:
        logger.warning(f"Conversation not found: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except ExternalServiceError as e:
        logger.error(f"External service error getting conversation: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error getting conversation: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        await chat_service.close()


@router.delete("/conversations/{conversation_id}", response_model=BaseResponse)
async def delete_conversation(
    conversation_id: str,
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Delete a conversation and all its messages
    """
    try:
        deleted = await chat_service.delete_conversation(conversation_id)
        
        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )
        
        return BaseResponse(
            message=f"Conversation {conversation_id} deleted successfully"
        )
        
    except ExternalServiceError as e:
        logger.error(f"External service error deleting conversation: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error deleting conversation: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        await chat_service.close()


@router.post("/rag", response_model=ChatResponse)
async def rag_mode_chat(
    request: ChatRequest,
    document_ids: Optional[List[str]] = Query(None, description="List of document IDs to search in"),
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Handle RAG mode chat - document-based question answering
    """
    try:
        # Validate request
        if request.mode != "rag":
            raise HTTPException(
                status_code=400,
                detail="Invalid mode for RAG endpoint. Expected 'rag'."
            )
        
        response = await chat_service.rag_mode_chat(
            message=request.message,
            conversation_id=request.conversation_id,
            context=request.context,
            document_ids=document_ids
        )
        
        return response
        
    except ValidationError as e:
        logger.warning(f"Validation error in RAG mode chat: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except ExternalServiceError as e:
        logger.error(f"External service error in RAG mode chat: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error in RAG mode chat: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        await chat_service.close()


@router.post("/agent", response_model=ChatResponse)
async def agent_mode_chat(
    request: ChatRequest,
    available_tools: Optional[List[str]] = Query(None, description="List of specific tools to make available"),
    max_tool_calls: int = Query(5, ge=1, le=10, description="Maximum number of tool calls allowed"),
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Handle Agent mode chat - autonomous task execution with MCP tools
    """
    try:
        # Validate request
        if request.mode != "agent":
            raise HTTPException(
                status_code=400,
                detail="Invalid mode for Agent endpoint. Expected 'agent'."
            )
        
        response = await chat_service.agent_mode_chat(
            message=request.message,
            conversation_id=request.conversation_id,
            context=request.context,
            available_tools=available_tools,
            max_tool_calls=max_tool_calls
        )
        
        return response
        
    except ValidationError as e:
        logger.warning(f"Validation error in Agent mode chat: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except ExternalServiceError as e:
        logger.error(f"External service error in Agent mode chat: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error in Agent mode chat: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        await chat_service.close()


@router.get("/agent/tools", response_model=List[Dict])
async def get_available_tools(
    available_tools: Optional[List[str]] = Query(None, description="Filter by specific tool names"),
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Get information about available MCP tools for Agent mode
    """
    try:
        from services.agent_service import AgentService
        
        # Get LLM service and create agent service
        llm_service = await chat_service._get_llm_service()
        agent_service = AgentService(llm_service)
        
        tools_info = await agent_service.get_available_tools_info(available_tools)
        
        return tools_info
        
    except ExternalServiceError as e:
        logger.error(f"External service error getting tools: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error getting tools: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        await chat_service.close()


@router.post("/agent/tools/validate", response_model=Dict[str, bool])
async def validate_tools(
    tool_names: List[str],
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    Validate which tools are currently available
    """
    try:
        from services.agent_service import AgentService
        
        # Get LLM service and create agent service
        llm_service = await chat_service._get_llm_service()
        agent_service = AgentService(llm_service)
        
        validation_result = await agent_service.validate_tool_availability(tool_names)
        
        return validation_result
        
    except ExternalServiceError as e:
        logger.error(f"External service error validating tools: {str(e)}")
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error validating tools: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
    finally:
        await chat_service.close()