import asyncio
import json
import logging
import re
import time
from typing import Dict, List, Optional, Any, Tuple
from uuid import uuid4

from models.mcp import MCPTool, MCPToolCall, MCPToolResult
from services.mcp_manager import mcp_manager
from services.llm_service import LLMService, LLMMessage
from exceptions.base import ValidationError, ExternalServiceError

logger = logging.getLogger(__name__)


class AgentService:
    """Enhanced service for Agent mode with improved MCP integration"""
    
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service
        self.max_iterations = 10
        self.tool_call_timeout = 30
    
    async def execute_agent_task(
        self,
        message: str,
        conversation_history: List[LLMMessage],
        available_tools: Optional[List[str]] = None,
        max_tool_calls: int = 5
    ) -> Tuple[str, List[MCPToolResult]]:
        """
        Execute an agent task with iterative tool usage
        
        Returns:
            Tuple of (final_response, tools_used)
        """
        try:
            # Get available MCP tools
            all_tools = await mcp_manager.get_available_tools()
            
            # Filter tools if specific tools are requested
            if available_tools:
                filtered_tools = [tool for tool in all_tools if tool.name in available_tools]
            else:
                filtered_tools = all_tools
            
            # Prepare system message with tools
            system_message = self._create_agent_system_message(filtered_tools)
            
            # Build conversation context
            messages = [LLMMessage("system", system_message)]
            messages.extend(conversation_history)
            messages.append(LLMMessage("user", message))
            
            # Execute agent loop
            tools_used = []
            iteration_count = 0
            
            while iteration_count < self.max_iterations and len(tools_used) < max_tool_calls:
                iteration_count += 1
                
                # Get LLM response
                llm_response = await self.llm_service.chat_completion(messages)
                response_content = llm_response.content
                
                # Check for tool calls
                tool_calls = self._extract_tool_calls(response_content)
                
                if not tool_calls:
                    # No more tool calls, return final response
                    return response_content, tools_used
                
                # Execute tool calls
                messages.append(LLMMessage("assistant", response_content))
                
                for tool_call in tool_calls:
                    if len(tools_used) >= max_tool_calls:
                        break
                    
                    try:
                        # Execute the tool
                        tool_result = await self._execute_tool_with_timeout(
                            tool_call["name"], 
                            tool_call["parameters"]
                        )
                        tools_used.append(tool_result)
                        
                        # Add tool result to conversation
                        tool_message = self._format_tool_result_message(tool_result)
                        messages.append(LLMMessage("user", tool_message))
                        
                    except Exception as e:
                        logger.error(f"Tool execution failed: {e}")
                        error_message = f"Tool '{tool_call['name']}' failed: {str(e)}"
                        messages.append(LLMMessage("user", error_message))
            
            # Get final response after tool executions
            final_response = await self.llm_service.chat_completion(messages)
            return final_response.content, tools_used
            
        except Exception as e:
            logger.error(f"Agent task execution failed: {e}")
            raise ExternalServiceError("Agent", f"Task execution failed: {str(e)}")
    
    def _create_agent_system_message(self, tools: List[MCPTool]) -> str:
        """Create system message with tool descriptions"""
        if not tools:
            return """You are an AI agent assistant. You can help users with various tasks through conversation.
            
Currently, no tools are available. Please respond to the user's request using your knowledge and reasoning capabilities."""
        
        tools_description = []
        for tool in tools:
            tool_desc = f"**{tool.name}**: {tool.description}"
            if tool.parameters:
                params = []
                for param_name, param_info in tool.parameters.items():
                    if isinstance(param_info, dict):
                        param_type = param_info.get("type", "string")
                        param_desc = param_info.get("description", "")
                        params.append(f"  - {param_name} ({param_type}): {param_desc}")
                    else:
                        params.append(f"  - {param_name}: {param_info}")
                
                if params:
                    tool_desc += "\n" + "\n".join(params)
            
            tools_description.append(tool_desc)
        
        tools_text = "\n\n".join(tools_description)
        
        return f"""You are an AI agent with access to tools that can help you complete tasks autonomously.

Available tools:
{tools_text}

Guidelines for tool usage:
1. Analyze the user's request carefully to determine which tools might be helpful
2. Use tools when they can provide better information or perform actions you cannot do directly
3. To use a tool, respond with a JSON object in this exact format:
   {{"tool_call": {{"name": "tool_name", "parameters": {{"param1": "value1", "param2": "value2"}}}}}}
4. You can use multiple tools by including multiple JSON objects in your response
5. After using tools, provide a natural language summary of what you accomplished
6. If no tools are needed, respond normally with helpful information
7. Be efficient and only use tools when they add value to your response

Remember: Always format tool calls as valid JSON objects with the exact structure shown above."""
    
    def _extract_tool_calls(self, response: str) -> List[Dict[str, Any]]:
        """Extract tool calls from LLM response"""
        tool_calls = []
        
        try:
            # Look for complete JSON objects containing tool_call
            # More flexible pattern to handle nested braces
            json_pattern = r'\{[^{}]*"tool_call"[^{}]*\{[^{}]*\}[^{}]*\}'
            matches = re.findall(json_pattern, response, re.DOTALL)
            
            for match in matches:
                try:
                    # Try to parse as JSON
                    data = json.loads(match)
                    if "tool_call" in data and isinstance(data["tool_call"], dict):
                        tool_call_data = data["tool_call"]
                        if "name" in tool_call_data:
                            tool_calls.append({
                                "name": tool_call_data["name"],
                                "parameters": tool_call_data.get("parameters", {})
                            })
                except json.JSONDecodeError:
                    continue
            
            # Fallback: look for tool_call objects with better brace matching
            if not tool_calls:
                # Find all potential JSON objects in the response
                brace_stack = []
                start_idx = -1
                
                for i, char in enumerate(response):
                    if char == '{':
                        if not brace_stack:
                            start_idx = i
                        brace_stack.append(char)
                    elif char == '}' and brace_stack:
                        brace_stack.pop()
                        if not brace_stack and start_idx != -1:
                            # Found complete JSON object
                            json_str = response[start_idx:i+1]
                            if "tool_call" in json_str:
                                try:
                                    data = json.loads(json_str)
                                    if "tool_call" in data and isinstance(data["tool_call"], dict):
                                        tool_call_data = data["tool_call"]
                                        if "name" in tool_call_data:
                                            tool_calls.append({
                                                "name": tool_call_data["name"],
                                                "parameters": tool_call_data.get("parameters", {})
                                            })
                                except json.JSONDecodeError:
                                    continue
                            start_idx = -1
            
        except Exception as e:
            logger.warning(f"Error extracting tool calls: {e}")
        
        return tool_calls
    
    async def _execute_tool_with_timeout(self, tool_name: str, parameters: Dict[str, Any]) -> MCPToolResult:
        """Execute tool with timeout protection"""
        start_time = time.time()
        
        try:
            # Create tool call
            tool_call = MCPToolCall(
                tool_name=tool_name,
                parameters=parameters,
                call_id=str(uuid4())
            )
            
            # Execute with timeout
            result = await asyncio.wait_for(
                mcp_manager.execute_tool(tool_name, parameters),
                timeout=self.tool_call_timeout
            )
            
            return result
            
        except asyncio.TimeoutError:
            execution_time = time.time() - start_time
            logger.error(f"Tool {tool_name} execution timed out after {execution_time:.2f}s")
            
            return MCPToolResult(
                call_id=str(uuid4()),
                tool_name=tool_name,
                success=False,
                error=f"Tool execution timed out after {self.tool_call_timeout}s",
                execution_time=execution_time
            )
        
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Tool {tool_name} execution failed: {e}")
            
            return MCPToolResult(
                call_id=str(uuid4()),
                tool_name=tool_name,
                success=False,
                error=str(e),
                execution_time=execution_time
            )
    
    def _format_tool_result_message(self, result: MCPToolResult) -> str:
        """Format tool result as a message for the conversation"""
        if result.success:
            return f"Tool '{result.tool_name}' executed successfully. Result: {json.dumps(result.result, indent=2)}"
        else:
            return f"Tool '{result.tool_name}' failed with error: {result.error}"
    
    async def get_available_tools_info(self, available_tools: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Get information about available tools for frontend display"""
        try:
            all_tools = await mcp_manager.get_available_tools()
            
            # Filter tools if specific tools are requested
            if available_tools:
                filtered_tools = [tool for tool in all_tools if tool.name in available_tools]
            else:
                filtered_tools = all_tools
            
            tools_info = []
            for tool in filtered_tools:
                tools_info.append({
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                    "server_name": tool.server_name
                })
            
            return tools_info
            
        except Exception as e:
            logger.error(f"Failed to get tools info: {e}")
            return []
    
    async def validate_tool_availability(self, tool_names: List[str]) -> Dict[str, bool]:
        """Validate which tools are currently available"""
        try:
            available_tools = await mcp_manager.get_available_tools()
            available_names = {tool.name for tool in available_tools}
            
            return {name: name in available_names for name in tool_names}
            
        except Exception as e:
            logger.error(f"Failed to validate tool availability: {e}")
            return {name: False for name in tool_names}