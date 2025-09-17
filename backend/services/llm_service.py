from typing import List, Dict, Any, Optional, AsyncGenerator
import asyncio
import httpx
from openai import AsyncOpenAI, AsyncAzureOpenAI
from models.config import LLMConfig
from exceptions.base import ExternalServiceError, ConfigurationError, LLMConnectionError
from utils.circuit_breaker import circuit_breaker_manager, CircuitBreakerConfig
from utils.retry import retry_on_failure, RetryConfig
from config.logging import LoggerMixin
import logging

logger = logging.getLogger(__name__)


class LLMMessage:
    """LLM message model"""
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content
    
    def to_dict(self) -> Dict[str, str]:
        return {"role": self.role, "content": self.content}


class LLMResponse:
    """LLM response model"""
    def __init__(self, content: str, model: str, usage: Optional[Dict[str, Any]] = None):
        self.content = content
        self.model = model
        self.usage = usage or {}


class LLMService(LoggerMixin):
    """Enhanced service for interacting with LLM providers with circuit breaker and retry logic"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
        self._client = None
        self._circuit_breaker = circuit_breaker_manager.get_breaker(
            f"llm_{config.provider}",
            CircuitBreakerConfig(
                failure_threshold=3,
                recovery_timeout=30,
                success_threshold=2,
                timeout=config.timeout
            )
        )
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the appropriate LLM client based on configuration"""
        try:
            # Validate configuration before initializing client
            self._validate_config()
            
            if self.config.provider == "azure_openai":
                self._client = AsyncAzureOpenAI(
                    api_key=self.config.api_key,
                    azure_endpoint=self.config.endpoint,
                    api_version="2024-02-01",
                    timeout=self.config.timeout
                )
            elif self.config.provider in ["openai", "openai_compatible"]:
                self._client = AsyncOpenAI(
                    api_key=self.config.api_key,
                    base_url=self.config.endpoint,
                    timeout=self.config.timeout
                )
            elif self.config.provider == "anthropic":
                # For Anthropic, we would use a different client
                # For now, raise an error as it's not fully implemented
                raise ConfigurationError("Anthropic provider is not yet fully implemented")
            else:
                raise ConfigurationError(f"Unsupported LLM provider: {self.config.provider}")
                
            self.log_info(
                f"Initialized LLM client for provider: {self.config.provider}",
                extra={
                    "provider": self.config.provider,
                    "model": self.config.model_name,
                    "endpoint": self.config.endpoint
                }
            )
        except Exception as e:
            self.log_error(
                f"Failed to initialize LLM client: {str(e)}",
                extra={
                    "provider": self.config.provider,
                    "error": str(e)
                }
            )
            raise ConfigurationError(f"Failed to initialize LLM client: {str(e)}")
    
    def _validate_config(self):
        """Validate LLM configuration before initializing client"""
        if not self.config.api_key or not self.config.api_key.strip():
            raise ConfigurationError("API key is required")
        
        if self.config.provider == "azure_openai":
            if not self.config.endpoint or not self.config.endpoint.strip():
                raise ConfigurationError("Azure endpoint is required for Azure OpenAI")
            if not self.config.model_name or not self.config.model_name.strip():
                raise ConfigurationError("Model/deployment name is required for Azure OpenAI")
        elif self.config.provider in ["openai_compatible", "other"]:
            if not self.config.endpoint or not self.config.endpoint.strip():
                raise ConfigurationError("Endpoint is required for this provider")
            if not self.config.model_name or not self.config.model_name.strip():
                raise ConfigurationError("Model name is required for this provider")
        elif self.config.provider == "openai":
            # OpenAI uses standard endpoint, but we should validate the endpoint if provided
            if self.config.endpoint and not self.config.endpoint.strip():
                # If endpoint is provided but empty, use default
                self.config.endpoint = "https://api.openai.com/v1"
        elif self.config.provider == "anthropic":
            # Anthropic uses standard endpoint
            if not self.config.endpoint or not self.config.endpoint.strip():
                self.config.endpoint = "https://api.anthropic.com"
    
    async def validate_connection(self) -> bool:
        """Validate the LLM connection by making a test request"""
        try:
            # Make a simple test request through circuit breaker
            async def _test_connection():
                test_messages = [
                    LLMMessage("user", "Hello, this is a connection test. Please respond with 'OK'.")
                ]
                
                response = await self._make_chat_request(
                    messages=test_messages,
                    max_tokens=10,
                    temperature=0.0
                )
                
                return response is not None and len(response.content) > 0
            
            result = await self._circuit_breaker.call(_test_connection)
            
            self.log_info(
                "LLM connection validation successful",
                extra={
                    "provider": self.config.provider,
                    "model": self.config.model_name
                }
            )
            
            return result
            
        except Exception as e:
            self.log_error(
                f"LLM connection validation failed: {str(e)}",
                extra={
                    "provider": self.config.provider,
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            raise LLMConnectionError(f"Connection validation failed: {str(e)}")
    
    async def chat_completion(
        self,
        messages: List[LLMMessage],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        stream: bool = False
    ) -> LLMResponse:
        """Generate chat completion with circuit breaker and retry logic"""
        if not self._client:
            raise ConfigurationError("LLM client not initialized")
        
        async def _chat_completion():
            return await self._make_chat_request(messages, max_tokens, temperature, stream)
        
        try:
            # Execute through circuit breaker
            response = await self._circuit_breaker.call(_chat_completion)
            
            self.log_info(
                "Chat completion successful",
                extra={
                    "provider": self.config.provider,
                    "model": self.config.model_name,
                    "message_count": len(messages),
                    "max_tokens": max_tokens or self.config.max_tokens,
                    "temperature": temperature if temperature is not None else self.config.temperature,
                    "stream": stream
                }
            )
            
            return response
            
        except Exception as e:
            self.log_error(
                f"Chat completion failed: {str(e)}",
                extra={
                    "provider": self.config.provider,
                    "model": self.config.model_name,
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "message_count": len(messages)
                }
            )
            raise LLMConnectionError(f"Chat completion failed: {str(e)}")
    
    @retry_on_failure(
        max_attempts=3,
        base_delay=1.0,
        max_delay=10.0,
        retryable_exceptions=[httpx.TimeoutException, httpx.ConnectError, ConnectionError]
    )
    async def _make_chat_request(
        self,
        messages: List[LLMMessage],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        stream: bool = False
    ) -> LLMResponse:
        """Make the actual chat request with retry logic"""
        # Prepare parameters
        params = {
            "model": self.config.model_name,
            "messages": [msg.to_dict() for msg in messages],
            "max_tokens": max_tokens or self.config.max_tokens,
            "temperature": temperature if temperature is not None else self.config.temperature,
            "stream": stream
        }
        
        # Make the request
        response = await self._client.chat.completions.create(**params)
        
        if stream:
            # Handle streaming response
            return self._handle_streaming_response(response)
        else:
            # Handle regular response
            return self._handle_response(response)
    
    async def chat_completion_stream(
        self,
        messages: List[LLMMessage],
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> AsyncGenerator[str, None]:
        """Generate streaming chat completion"""
        if not self._client:
            raise ConfigurationError("LLM client not initialized")
        
        try:
            # Prepare parameters
            params = {
                "model": self.config.model_name,
                "messages": [msg.to_dict() for msg in messages],
                "max_tokens": max_tokens or self.config.max_tokens,
                "temperature": temperature if temperature is not None else self.config.temperature,
                "stream": True
            }
            
            # Make the streaming request
            stream = await self._client.chat.completions.create(**params)
            
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"LLM streaming completion failed: {str(e)}")
            raise ExternalServiceError("LLM", f"Streaming completion failed: {str(e)}")
    
    async def generate_embedding(self, text: str, model: Optional[str] = None) -> List[float]:
        """Generate embedding for text with circuit breaker and retry logic"""
        if not self._client:
            raise ConfigurationError("LLM client not initialized")
        
        async def _generate_embedding():
            return await self._make_embedding_request(text, model)
        
        try:
            # Execute through circuit breaker
            embedding = await self._circuit_breaker.call(_generate_embedding)
            
            self.log_info(
                "Embedding generation successful",
                extra={
                    "provider": self.config.provider,
                    "model": model or "text-embedding-ada-002",
                    "text_length": len(text)
                }
            )
            
            return embedding
            
        except Exception as e:
            self.log_error(
                f"Embedding generation failed: {str(e)}",
                extra={
                    "provider": self.config.provider,
                    "model": model or "text-embedding-ada-002",
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "text_length": len(text)
                }
            )
            raise LLMConnectionError(f"Embedding generation failed: {str(e)}")
    
    @retry_on_failure(
        max_attempts=3,
        base_delay=1.0,
        max_delay=10.0,
        retryable_exceptions=[httpx.TimeoutException, httpx.ConnectError, ConnectionError]
    )
    async def _make_embedding_request(self, text: str, model: Optional[str] = None) -> List[float]:
        """Make the actual embedding request with retry logic"""
        # Use text-embedding-ada-002 as default embedding model
        embedding_model = model or "text-embedding-ada-002"
        
        # Make the embedding request
        response = await self._client.embeddings.create(
            model=embedding_model,
            input=text
        )
        
        if not response.data:
            raise LLMConnectionError("No embedding data returned")
        
        return response.data[0].embedding
    
    def _handle_response(self, response) -> LLMResponse:
        """Handle regular (non-streaming) response"""
        if not response.choices:
            raise ExternalServiceError("LLM", "No response choices returned")
        
        choice = response.choices[0]
        content = choice.message.content or ""
        
        usage = {}
        if hasattr(response, 'usage') and response.usage:
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
        
        return LLMResponse(
            content=content,
            model=response.model,
            usage=usage
        )
    
    def _handle_streaming_response(self, response) -> LLMResponse:
        """Handle streaming response (placeholder for future implementation)"""
        # This is a placeholder - streaming responses are handled differently
        # in the chat_completion_stream method
        raise NotImplementedError("Use chat_completion_stream for streaming responses")
    
    async def close(self):
        """Close the LLM client connection"""
        if self._client and hasattr(self._client, 'close'):
            await self._client.close()


class LLMServiceFactory:
    """Factory for creating LLM service instances"""
    
    @staticmethod
    def create_service(config: LLMConfig) -> LLMService:
        """Create an LLM service instance with the given configuration"""
        return LLMService(config)
    
    @staticmethod
    def create_default_service() -> LLMService:
        """Create an LLM service instance with default Azure OpenAI configuration"""
        default_config = LLMConfig(
            provider="azure_openai",
            api_key="",  # Will need to be configured
            endpoint="",  # Will need to be configured
            model_name="gpt-3.5-turbo",
            temperature=0.7,
            max_tokens=4000,
            timeout=30
        )
        return LLMService(default_config)