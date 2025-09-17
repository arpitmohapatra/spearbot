from typing import List, Optional, Dict, Any
import time
import logging
from uuid import uuid4
from datetime import datetime
from sqlalchemy.orm import Session

from models.chat import Message, ChatResponse, ConversationHistory, ConversationSummary
from models.config import LLMConfig
from services.llm_service import LLMService, LLMMessage, LLMServiceFactory
from services.config_service import ConfigService
from services.vector_service import vector_service
from services.mcp_manager import mcp_manager
from services.agent_service import AgentService
from database.models import SessionLocal, ConversationModel, MessageModel
from exceptions.base import ValidationError, ExternalServiceError, NotFoundError

logger = logging.getLogger(__name__)


class ChatService:
    """Service for handling chat functionality across all modes"""
    
    def __init__(self, config_service: ConfigService):
        self.config_service = config_service
        self._llm_service: Optional[LLMService] = None
    
    async def _get_llm_service(self) -> LLMService:
        """Get or create LLM service instance"""
        if not self._llm_service:
            try:
                llm_config = self.config_service.get_llm_config()
                if not llm_config:
                    raise ExternalServiceError("LLM", "No LLM configuration found. Please configure your LLM settings first.")
                
                # Validate that required fields are present
                if not llm_config.api_key or not llm_config.api_key.strip():
                    raise ExternalServiceError("LLM", "LLM API key is not configured. Please configure your LLM settings.")
                
                self._llm_service = LLMServiceFactory.create_service(llm_config)
            except Exception as e:
                logger.error(f"Failed to initialize LLM service: {str(e)}")
                raise ExternalServiceError("LLM", f"Failed to initialize LLM service: {str(e)}")
        return self._llm_service
    
    async def ask_mode_chat(
        self, 
        message: str, 
        conversation_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> ChatResponse:
        """Handle Ask mode chat - direct conversation with LLM"""
        start_time = time.time()
        
        try:
            # Validate input
            if not message or not message.strip():
                raise ValidationError("Message cannot be empty")
            
            # Get or create conversation
            if not conversation_id:
                conversation_id = str(uuid4())
            
            # Get conversation history
            history = await self._get_conversation_history(conversation_id, "ask")
            
            # Prepare messages for LLM
            llm_messages = []
            
            # Add system message if this is a new conversation
            if not history.messages:
                system_message = "You are a helpful AI assistant. Provide clear, accurate, and helpful responses to user questions."
                llm_messages.append(LLMMessage("system", system_message))
            
            # Add conversation history
            for msg in history.messages[-10:]:  # Keep last 10 messages for context
                llm_messages.append(LLMMessage(msg.role, msg.content))
            
            # Add current user message
            llm_messages.append(LLMMessage("user", message))
            
            # Get LLM response
            llm_service = await self._get_llm_service()
            llm_response = await llm_service.chat_completion(llm_messages)
            
            # Create user message
            user_message = Message(
                role="user",
                content=message,
                mode="ask",
                metadata=context
            )
            
            # Create assistant message
            assistant_message = Message(
                role="assistant",
                content=llm_response.content,
                mode="ask",
                metadata={
                    "model": llm_response.model,
                    "usage": llm_response.usage
                }
            )
            
            # Save messages to database
            await self._save_messages(conversation_id, [user_message, assistant_message], "ask")
            
            processing_time = time.time() - start_time
            
            return ChatResponse(
                message=assistant_message,
                conversation_id=conversation_id,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Ask mode chat failed: {str(e)}")
            if isinstance(e, (ValidationError, ExternalServiceError)):
                raise
            raise ExternalServiceError("Chat", f"Ask mode chat failed: {str(e)}")
    
    async def get_conversation_history(
        self, 
        conversation_id: str, 
        mode: str
    ) -> ConversationHistory:
        """Get conversation history by ID"""
        return await self._get_conversation_history(conversation_id, mode)
    
    async def list_conversations(
        self, 
        mode: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[ConversationSummary]:
        """List conversations with optional mode filter"""
        try:
            with SessionLocal() as db:
                query = db.query(ConversationModel)
                
                if mode:
                    query = query.filter(ConversationModel.mode == mode)
                
                conversations = query.order_by(
                    ConversationModel.updated_at.desc()
                ).offset(offset).limit(limit).all()
                
                summaries = []
                for conv in conversations:
                    summaries.append(ConversationSummary(
                        conversation_id=conv.id,
                        mode=conv.mode,
                        message_count=conv.message_count,
                        last_message=conv.last_message,
                        created_at=conv.created_at,
                        updated_at=conv.updated_at
                    ))
                
                return summaries
                
        except Exception as e:
            logger.error(f"Failed to list conversations: {str(e)}")
            raise ExternalServiceError("Database", f"Failed to list conversations: {str(e)}")
    
    async def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and all its messages"""
        try:
            with SessionLocal() as db:
                # Delete messages first
                db.query(MessageModel).filter(
                    MessageModel.conversation_id == conversation_id
                ).delete()
                
                # Delete conversation
                deleted = db.query(ConversationModel).filter(
                    ConversationModel.id == conversation_id
                ).delete()
                
                db.commit()
                return deleted > 0
                
        except Exception as e:
            logger.error(f"Failed to delete conversation {conversation_id}: {str(e)}")
            raise ExternalServiceError("Database", f"Failed to delete conversation: {str(e)}")
    
    async def _get_conversation_history(
        self, 
        conversation_id: str, 
        mode: str
    ) -> ConversationHistory:
        """Internal method to get conversation history"""
        try:
            with SessionLocal() as db:
                # Get conversation
                conversation = db.query(ConversationModel).filter(
                    ConversationModel.id == conversation_id
                ).first()
                
                if not conversation:
                    # Create new conversation
                    conversation = ConversationModel(
                        id=conversation_id,
                        mode=mode,
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    db.add(conversation)
                    db.commit()
                
                # Get messages
                message_models = db.query(MessageModel).filter(
                    MessageModel.conversation_id == conversation_id
                ).order_by(MessageModel.timestamp.asc()).all()
                
                messages = []
                for msg_model in message_models:
                    messages.append(Message(
                        id=msg_model.id,
                        role=msg_model.role,
                        content=msg_model.content,
                        timestamp=msg_model.timestamp,
                        mode=msg_model.mode,
                        metadata=msg_model.get_metadata()
                    ))
                
                return ConversationHistory(
                    conversation_id=conversation_id,
                    messages=messages,
                    mode=conversation.mode,
                    created_at=conversation.created_at,
                    updated_at=conversation.updated_at
                )
                
        except Exception as e:
            logger.error(f"Failed to get conversation history: {str(e)}")
            raise ExternalServiceError("Database", f"Failed to get conversation history: {str(e)}")
    
    async def _save_messages(
        self, 
        conversation_id: str, 
        messages: List[Message], 
        mode: str
    ) -> None:
        """Internal method to save messages to database"""
        try:
            with SessionLocal() as db:
                # Save messages
                for message in messages:
                    message_model = MessageModel(
                        id=message.id,
                        conversation_id=conversation_id,
                        role=message.role,
                        content=message.content,
                        timestamp=message.timestamp,
                        mode=message.mode
                    )
                    message_model.set_metadata(message.metadata or {})
                    db.add(message_model)
                
                # Update conversation
                conversation = db.query(ConversationModel).filter(
                    ConversationModel.id == conversation_id
                ).first()
                
                if conversation:
                    conversation.updated_at = datetime.now()
                    conversation.message_count += len(messages)
                    # Update last message with the last assistant message
                    for message in reversed(messages):
                        if message.role == "assistant":
                            conversation.last_message = message.content[:200] + "..." if len(message.content) > 200 else message.content
                            break
                
                db.commit()
                
        except Exception as e:
            logger.error(f"Failed to save messages: {str(e)}")
            raise ExternalServiceError("Database", f"Failed to save messages: {str(e)}")
    
    async def rag_mode_chat(
        self, 
        message: str, 
        conversation_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        document_ids: Optional[List[str]] = None
    ) -> ChatResponse:
        """Handle RAG mode chat - document-based question answering"""
        start_time = time.time()
        
        try:
            # Validate input
            if not message or not message.strip():
                raise ValidationError("Message cannot be empty")
            
            # Get or create conversation
            if not conversation_id:
                conversation_id = str(uuid4())
            
            # Get conversation history
            history = await self._get_conversation_history(conversation_id, "rag")
            
            # Generate embedding for the query
            llm_service = await self._get_llm_service()
            query_embedding = await llm_service.generate_embedding(message)
            
            # Search for relevant document chunks
            search_results = await vector_service.search_similar_chunks(
                query_embedding=query_embedding,
                top_k=5,
                document_ids=document_ids
            )
            
            # Prepare context from retrieved documents
            context_text = ""
            sources = []
            relevance_threshold = 0.4  # Minimum relevance score for chunks (increased for better precision)
            min_chunks_required = 1    # Minimum number of relevant chunks needed
            min_context_length = 50    # Minimum context length to consider sufficient
            
            if search_results:
                context_chunks = []
                for result in search_results:
                    if result.relevance_score > relevance_threshold:
                        context_chunks.append(result.chunk.content)
                        sources.append({
                            "document_id": result.chunk.document_id,
                            "chunk_id": result.chunk.id,
                            "content": result.chunk.content[:200] + "..." if len(result.chunk.content) > 200 else result.chunk.content,
                            "relevance_score": result.relevance_score,
                            "metadata": result.chunk.metadata
                        })
                
                context_text = "\n\n".join(context_chunks)
            
            # Check if we have enough relevant content to answer the question
            if len(sources) < min_chunks_required or not context_text.strip() or len(context_text.strip()) < min_context_length:
                # No relevant content found - return appropriate response without calling LLM
                logger.info(f"No relevant content found for query: '{message}'. Found {len(search_results)} results, {len(sources)} above threshold.")
                
                no_content_response = "I searched through the selected documents but couldn't find relevant information to answer your question. This could mean:\n\n" \
                                    "• The information you're looking for isn't covered in these documents\n" \
                                    "• Try rephrasing your question with different keywords\n" \
                                    "• Consider selecting additional documents that might contain the information\n" \
                                    "• Check if your question is specific enough or too broad for the document content"
                
                # Create user message
                user_message = Message(
                    role="user",
                    content=message,
                    mode="rag",
                    metadata={
                        **(context or {}),
                        "document_ids": document_ids or [],
                        "sources_found": len(search_results) if search_results else 0,
                        "relevant_sources": 0,
                        "search_performed": True
                    }
                )
                
                # Create assistant message indicating no relevant content found
                assistant_message = Message(
                    role="assistant",
                    content=no_content_response,
                    mode="rag",
                    metadata={
                        "no_relevant_content": True,
                        "sources_searched": len(search_results) if search_results else 0,
                        "relevance_threshold": relevance_threshold,
                        "search_performed": True
                    }
                )
                
                # Save messages to database
                await self._save_messages(conversation_id, [user_message, assistant_message], "rag")
                
                processing_time = time.time() - start_time
                
                return ChatResponse(
                    message=assistant_message,
                    conversation_id=conversation_id,
                    sources=[],  # No relevant sources
                    processing_time=processing_time
                )
            
            # Prepare messages for LLM
            llm_messages = []
            
            # Add system message for RAG mode
            if not history.messages:
                system_message = """You are a helpful AI assistant that answers questions based ONLY on the provided context documents. 
                
STRICT GUIDELINES:
- ONLY use information from the provided context to answer questions
- If the context doesn't contain the specific information needed, clearly state that the information is not available in the provided documents
- Never use your general knowledge to supplement missing information from the context
- Cite specific parts of the context when answering
- Be accurate and only reference what is explicitly stated in the context
- If the context is incomplete or unclear, acknowledge these limitations"""
                llm_messages.append(LLMMessage("system", system_message))
            
            # Add conversation history (last 8 messages for context)
            for msg in history.messages[-8:]:
                llm_messages.append(LLMMessage(msg.role, msg.content))
            
            # Add context and user message
            context_message = f"CONTEXT FROM DOCUMENTS (use ONLY this information):\n\n{context_text}\n\n---\n\nUSER QUESTION: {message}\n\nRemember: Answer based ONLY on the context above. If the context doesn't contain the answer, say so explicitly."
            
            llm_messages.append(LLMMessage("user", context_message))
            
            # Get LLM response
            llm_response = await llm_service.chat_completion(llm_messages)
            
            # Create user message
            user_message = Message(
                role="user",
                content=message,
                mode="rag",
                metadata={
                    **(context or {}),
                    "document_ids": document_ids or [],
                    "sources_found": len(sources)
                }
            )
            
            # Create assistant message
            assistant_message = Message(
                role="assistant",
                content=llm_response.content,
                mode="rag",
                metadata={
                    "model": llm_response.model,
                    "usage": llm_response.usage,
                    "sources_used": len(sources),
                    "context_length": len(context_text)
                }
            )
            
            # Save messages to database
            await self._save_messages(conversation_id, [user_message, assistant_message], "rag")
            
            processing_time = time.time() - start_time
            
            return ChatResponse(
                message=assistant_message,
                conversation_id=conversation_id,
                sources=sources,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"RAG mode chat failed: {str(e)}")
            if isinstance(e, (ValidationError, ExternalServiceError)):
                raise
            raise ExternalServiceError("Chat", f"RAG mode chat failed: {str(e)}")
    
    async def agent_mode_chat(
        self, 
        message: str, 
        conversation_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        available_tools: Optional[List[str]] = None,
        max_tool_calls: int = 5
    ) -> ChatResponse:
        """Handle Agent mode chat - autonomous task execution with MCP tools"""
        start_time = time.time()
        
        try:
            # Validate input
            if not message or not message.strip():
                raise ValidationError("Message cannot be empty")
            
            # Get or create conversation
            if not conversation_id:
                conversation_id = str(uuid4())
            
            # Get conversation history
            history = await self._get_conversation_history(conversation_id, "agent")
            
            # Get LLM service and create agent service
            llm_service = await self._get_llm_service()
            agent_service = AgentService(llm_service)
            
            # Prepare conversation history for agent
            llm_messages = []
            for msg in history.messages[-10:]:  # Keep last 10 messages for context
                llm_messages.append(LLMMessage(msg.role, msg.content))
            
            # Execute agent task
            response_content, tools_used = await agent_service.execute_agent_task(
                message=message,
                conversation_history=llm_messages,
                available_tools=available_tools,
                max_tool_calls=max_tool_calls
            )
            
            # Create user message
            user_message = Message(
                role="user",
                content=message,
                mode="agent",
                metadata={
                    **(context or {}),
                    "available_tools": available_tools or [],
                    "max_tool_calls": max_tool_calls
                }
            )
            
            # Create assistant message
            assistant_message = Message(
                role="assistant",
                content=response_content,
                mode="agent",
                metadata={
                    "tools_used": [result.tool_name for result in tools_used],
                    "tool_call_count": len(tools_used),
                    "tool_results": [
                        {
                            "tool_name": result.tool_name,
                            "success": result.success,
                            "execution_time": result.execution_time
                        } for result in tools_used
                    ]
                }
            )
            
            # Save messages to database
            await self._save_messages(conversation_id, [user_message, assistant_message], "agent")
            
            processing_time = time.time() - start_time
            
            return ChatResponse(
                message=assistant_message,
                conversation_id=conversation_id,
                tools_used=[result.tool_name for result in tools_used],
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Agent mode chat failed: {str(e)}")
            if isinstance(e, (ValidationError, ExternalServiceError)):
                raise
            raise ExternalServiceError("Chat", f"Agent mode chat failed: {str(e)}")
    
    async def close(self):
        """Close service connections"""
        if self._llm_service:
            await self._llm_service.close()