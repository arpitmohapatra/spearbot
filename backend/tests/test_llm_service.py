import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from services.llm_service import LLMService, LLMServiceFactory, LLMMessage, LLMResponse
from models.config import LLMConfig
from exceptions.base import ConfigurationError, ExternalServiceError


class TestLLMMessage:
    """Test LLM message model"""
    
    def test_create_message(self):
        """Test creating an LLM message"""
        message = LLMMessage("user", "Hello, world!")
        assert message.role == "user"
        assert message.content == "Hello, world!"
    
    def test_to_dict(self):
        """Test converting message to dictionary"""
        message = LLMMessage("assistant", "Hello back!")
        result = message.to_dict()
        assert result == {"role": "assistant", "content": "Hello back!"}


class TestLLMResponse:
    """Test LLM response model"""
    
    def test_create_response(self):
        """Test creating an LLM response"""
        usage = {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}
        response = LLMResponse("Hello!", "gpt-3.5-turbo", usage)
        
        assert response.content == "Hello!"
        assert response.model == "gpt-3.5-turbo"
        assert response.usage == usage
    
    def test_create_response_without_usage(self):
        """Test creating an LLM response without usage info"""
        response = LLMResponse("Hello!", "gpt-3.5-turbo")
        
        assert response.content == "Hello!"
        assert response.model == "gpt-3.5-turbo"
        assert response.usage == {}


class TestLLMService:
    """Test LLM service"""
    
    def test_initialize_azure_openai_client(self):
        """Test initializing Azure OpenAI client"""
        config = LLMConfig(
            provider="azure_openai",
            api_key="test-key",
            endpoint="https://test.openai.azure.com",
            model_name="gpt-3.5-turbo"
        )
        
        with patch('services.llm_service.AsyncAzureOpenAI') as mock_client:
            service = LLMService(config)
            mock_client.assert_called_once_with(
                api_key="test-key",
                azure_endpoint="https://test.openai.azure.com",
                api_version="2024-02-01",
                timeout=30
            )
    
    def test_initialize_openai_client(self):
        """Test initializing OpenAI client"""
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo"
        )
        
        with patch('services.llm_service.AsyncOpenAI') as mock_client:
            service = LLMService(config)
            mock_client.assert_called_once_with(
                api_key="test-key",
                base_url="https://api.openai.com/v1",
                timeout=30
            )
    
    def test_initialize_unsupported_provider(self):
        """Test initializing with unsupported provider"""
        config = LLMConfig(
            provider="unsupported",
            api_key="test-key",
            endpoint="https://test.com",
            model_name="test-model"
        )
        
        with pytest.raises(ConfigurationError, match="Unsupported LLM provider"):
            LLMService(config)
    
    @pytest.mark.asyncio
    async def test_validate_connection_success(self):
        """Test successful connection validation"""
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo"
        )
        
        # Mock the client and response
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "OK"
        mock_response.model = "gpt-3.5-turbo"
        mock_response.usage = None
        
        mock_client.chat.completions.create.return_value = mock_response
        
        with patch('services.llm_service.AsyncOpenAI', return_value=mock_client):
            service = LLMService(config)
            result = await service.validate_connection()
            assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_connection_failure(self):
        """Test connection validation failure"""
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo"
        )
        
        # Mock the client to raise an exception
        mock_client = AsyncMock()
        mock_client.chat.completions.create.side_effect = Exception("Connection failed")
        
        with patch('services.llm_service.AsyncOpenAI', return_value=mock_client):
            service = LLMService(config)
            with pytest.raises(ExternalServiceError, match="Connection validation failed"):
                await service.validate_connection()
    
    @pytest.mark.asyncio
    async def test_chat_completion_success(self):
        """Test successful chat completion"""
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo"
        )
        
        # Mock the client and response
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Hello back!"
        mock_response.model = "gpt-3.5-turbo"
        mock_response.usage = MagicMock()
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 5
        mock_response.usage.total_tokens = 15
        
        mock_client.chat.completions.create.return_value = mock_response
        
        with patch('services.llm_service.AsyncOpenAI', return_value=mock_client):
            service = LLMService(config)
            messages = [LLMMessage("user", "Hello!")]
            response = await service.chat_completion(messages)
            
            assert response.content == "Hello back!"
            assert response.model == "gpt-3.5-turbo"
            assert response.usage["prompt_tokens"] == 10
            assert response.usage["completion_tokens"] == 5
            assert response.usage["total_tokens"] == 15
    
    @pytest.mark.asyncio
    async def test_chat_completion_no_client(self):
        """Test chat completion without initialized client"""
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo"
        )
        
        with patch('services.llm_service.AsyncOpenAI', side_effect=Exception("Init failed")):
            with pytest.raises(ConfigurationError):
                service = LLMService(config)
    
    @pytest.mark.asyncio
    async def test_chat_completion_failure(self):
        """Test chat completion failure"""
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo"
        )
        
        # Mock the client to raise an exception
        mock_client = AsyncMock()
        mock_client.chat.completions.create.side_effect = Exception("API error")
        
        with patch('services.llm_service.AsyncOpenAI', return_value=mock_client):
            service = LLMService(config)
            messages = [LLMMessage("user", "Hello!")]
            
            with pytest.raises(ExternalServiceError, match="Chat completion failed"):
                await service.chat_completion(messages)
    
    @pytest.mark.asyncio
    async def test_chat_completion_stream(self):
        """Test streaming chat completion"""
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-3.5-turbo"
        )
        
        # Mock streaming response
        mock_client = AsyncMock()
        mock_chunk1 = MagicMock()
        mock_chunk1.choices = [MagicMock()]
        mock_chunk1.choices[0].delta.content = "Hello"
        
        mock_chunk2 = MagicMock()
        mock_chunk2.choices = [MagicMock()]
        mock_chunk2.choices[0].delta.content = " world!"
        
        async def mock_stream():
            yield mock_chunk1
            yield mock_chunk2
        
        mock_client.chat.completions.create.return_value = mock_stream()
        
        with patch('services.llm_service.AsyncOpenAI', return_value=mock_client):
            service = LLMService(config)
            messages = [LLMMessage("user", "Hello!")]
            
            chunks = []
            async for chunk in service.chat_completion_stream(messages):
                chunks.append(chunk)
            
            assert chunks == ["Hello", " world!"]


class TestLLMServiceFactory:
    """Test LLM service factory"""
    
    def test_create_service(self):
        """Test creating service with custom config"""
        config = LLMConfig(
            provider="openai",
            api_key="test-key",
            endpoint="https://api.openai.com/v1",
            model_name="gpt-4"
        )
        
        with patch('services.llm_service.AsyncOpenAI'):
            service = LLMServiceFactory.create_service(config)
            assert isinstance(service, LLMService)
            assert service.config.provider == "openai"
            assert service.config.model_name == "gpt-4"
    
    def test_create_default_service(self):
        """Test creating service with default config"""
        with patch('services.llm_service.AsyncAzureOpenAI'):
            service = LLMServiceFactory.create_default_service()
            assert isinstance(service, LLMService)
            assert service.config.provider == "azure_openai"
            assert service.config.model_name == "gpt-3.5-turbo"