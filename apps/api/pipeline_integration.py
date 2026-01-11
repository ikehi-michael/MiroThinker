"""Integration with MiroFlow pipeline - Properly transforms events for web UI"""
import sys
import os
import asyncio
import json
import re
from pathlib import Path
from typing import AsyncGenerator, Optional, List, Dict

# Add miroflow-agent to path
MIROFLOW_PATH = Path(__file__).parent.parent / "miroflow-agent"

_hydra_initialized = False
_cfg = None
_main_agent_tool_manager = None
_sub_agent_tool_managers = None
_output_formatter = None
_tool_definitions = None
_init_error: Optional[str] = None

async def init_miroflow_async():
    """Initialize MiroFlow configuration - async version"""
    global _hydra_initialized, _cfg, _main_agent_tool_manager
    global _sub_agent_tool_managers, _output_formatter, _tool_definitions, _init_error
    
    if _hydra_initialized:
        return True
    
    if _init_error:
        return False
    
    try:
        sys.path.insert(0, str(MIROFLOW_PATH))
        sys.path.insert(0, str(MIROFLOW_PATH / "src"))
        
        from dotenv import load_dotenv
        load_dotenv(MIROFLOW_PATH / ".env")
        
        from hydra import compose, initialize_config_dir
        from src.core.pipeline import create_pipeline_components
        
        config_dir = MIROFLOW_PATH / "conf"
        
        try:
            initialize_config_dir(config_dir=str(config_dir), version_base=None)
        except:
            pass
        
        overrides = [
            "llm=gpt-5",
            "llm.provider=openai",
            "llm.model_name=gpt-4.1-mini",
            "llm.base_url=https://api.openai.com/v1",
            "agent=single_agent_keep5",
            "benchmark=gaia-validation",
        ]
        
        _cfg = compose(config_name="config", overrides=overrides)
        
        _main_agent_tool_manager, _sub_agent_tool_managers, _output_formatter = (
            create_pipeline_components(_cfg)
        )
        
        _tool_definitions = await _main_agent_tool_manager.get_all_tool_definitions()
        
        _hydra_initialized = True
        print("✅ MiroFlow initialized successfully!")
        return True
        
    except Exception as e:
        _init_error = str(e)
        print(f"⚠️  MiroFlow initialization failed: {e}")
        print("   The API will use conversational fallback mode.")
        return False

def build_task_with_context(query: str, conversation_history: List[Dict]) -> str:
    """Build task description with conversation context"""
    if len(conversation_history) <= 1:
        return query
    
    context_parts = []
    recent = conversation_history[-7:-1] if len(conversation_history) > 7 else conversation_history[:-1]
    
    if recent:
        context_parts.append("Previous conversation context:")
        for msg in recent:
            role = "User" if msg["role"] == "user" else "Assistant"
            content = msg["content"][:500] + "..." if len(msg["content"]) > 500 else msg["content"]
            context_parts.append(f"{role}: {content}")
        context_parts.append("")
        context_parts.append("Current request:")
    
    context_parts.append(query)
    return "\n".join(context_parts)

def clean_boxed_answer(text: str) -> str:
    """Remove \\boxed{} formatting from text"""
    # Match \boxed{...} pattern
    match = re.search(r'\\boxed\{(.+?)\}', text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text


def strip_think_tags(text: str) -> str:
    """Remove <think>...</think> tags and their content from text"""
    # Remove <think>...</think> blocks (the thinking content is already sent separately)
    cleaned = re.sub(r'<think>[\s\S]*?</think>\s*', '', text, flags=re.IGNORECASE)
    return cleaned.strip()

def format_tool_call_for_display(tool_name: str, tool_input: dict) -> str:
    """Format a tool call into human-readable text for the thinking panel"""
    
    # Map tool names to friendly descriptions
    tool_descriptions = {
        "create_sandbox": "Creating a code sandbox environment...",
        "run_python_code": "Executing Python code...",
        "google_search": "Searching the web...",
        "web_search": "Searching the web...",
        "scrape_url": "Reading web page content...",
        "jina_scrape_llm_summary": "Analyzing web page...",
        "read_file": "Reading file...",
    }
    
    # Get friendly name or generate one
    friendly_name = tool_descriptions.get(tool_name)
    if not friendly_name:
        # Convert tool_name to readable format
        friendly_name = tool_name.replace("_", " ").title() + "..."
    
    # Format based on tool type
    if tool_name == "run_python_code" and tool_input:
        code = tool_input.get("code_block", tool_input.get("code", ""))
        if code:
            # Truncate very long code
            if len(code) > 300:
                code = code[:300] + "\n# ... (code continues)"
            return f"Running Python code:\n```python\n{code}\n```"
    
    if tool_name in ["google_search", "web_search"] and tool_input:
        query = tool_input.get("query", tool_input.get("q", ""))
        if query:
            return f"Searching for: \"{query}\""
    
    if tool_name == "scrape_url" and tool_input:
        url = tool_input.get("url", "")
        if url:
            return f"Reading content from: {url}"
    
    if tool_name == "create_sandbox":
        return "Creating a code execution environment..."
    
    # Default: just return the friendly name
    return f"Using tool: {friendly_name}"

def format_tool_result_for_display(tool_name: str, result: str) -> str:
    """Format a tool result into human-readable text"""
    
    result_str = str(result)
    
    # Handle sandbox creation result
    if tool_name == "create_sandbox":
        if "sandbox_id" in result_str.lower():
            return "Code sandbox ready."
        return "Sandbox created successfully."
    
    # Handle Python code execution results
    if tool_name == "run_python_code":
        # Try to parse execution result
        try:
            if "Execution" in result_str:
                # Extract the actual result from execution output
                if "Results:" in result_str:
                    # Parse out the result value
                    import re
                    match = re.search(r'Result\((\d+[\d,]*)\)', result_str)
                    if match:
                        return f"Code output: {match.group(1)}"
                    
                    # Try to find stdout
                    stdout_match = re.search(r"stdout: \['([^']+)'\]", result_str)
                    if stdout_match:
                        return f"Output:\n{stdout_match.group(1)}"
                
                # Check for errors
                if "Error:" in result_str:
                    return f"Execution error - retrying..."
                
                return "Code executed successfully."
        except:
            pass
        
        # Truncate long results
        if len(result_str) > 200:
            return f"Result: {result_str[:200]}..."
        return f"Result: {result_str}"
    
    # Handle search results
    if tool_name in ["google_search", "web_search"]:
        if len(result_str) > 300:
            return f"Found relevant search results."
        return result_str
    
    # Handle web scraping results
    if tool_name in ["scrape_url", "jina_scrape_llm_summary"]:
        return "Page content retrieved successfully."
    
    # Default: truncate long results
    if len(result_str) > 200:
        return f"Result: {result_str[:200]}..."
    return f"Result: {result_str}"

def transform_miroflow_event(event: dict) -> Optional[dict]:
    """Transform MiroFlow events to frontend-compatible format"""
    event_type = event.get("event")
    data = event.get("data", {})
    
    # Noise patterns to filter out
    noise_patterns = [
        "thinking...",
        "preparing response...",
        "processing...",
        "analyzing...",
        "active",
        "starting: main",
        "starting:",
        "summary",
    ]
    
    def is_noise(text: str) -> bool:
        if not text or len(text.strip()) < 5:
            return True
        lower = text.lower().strip()
        return any(lower == noise or lower.startswith(noise) for noise in noise_patterns)
    
    # Handle thinking events - filter noise and pass through
    if event_type == "thinking":
        content = data.get("content", "")
        if content and not is_noise(content):
            return {
                "event": "thinking",
                "data": {"content": content}
            }
        return None
    
    # Handle tool_call events
    if event_type == "tool_call":
        tool_name = data.get("tool_name", "")
        tool_input = data.get("tool_input", {})
        
        # show_text is the final response - convert to message
        if tool_name == "show_text":
            text = tool_input.get("text", "")
            # Clean up boxed formatting
            text = clean_boxed_answer(text)
            # Remove <think> tags - thinking is already sent via thinking events
            text = strip_think_tags(text)
            if text:
                return {
                    "event": "message",
                    "data": {"delta": {"content": text}}
                }
            return None
        
        # show_error - convert to error event
        if tool_name == "show_error":
            return {
                "event": "error",
                "data": {"error": tool_input.get("error", "Unknown error")}
            }
        
        # Actual tool calls - format nicely for display
        formatted = format_tool_call_for_display(tool_name, tool_input)
        
        return {
            "event": "thinking",
            "data": {"content": formatted}
        }
    
    # Handle tool_result events - show as thinking
    if event_type == "tool_result":
        tool_name = data.get("tool_name", "tool")
        result = data.get("result", "")
        if result:
            formatted_result = format_tool_result_for_display(tool_name, result)
            if formatted_result:
                return {
                    "event": "thinking", 
                    "data": {"content": formatted_result}
                }
        return None
    
    # Handle message events - SKIP these since we get the response from show_text
    # MiroFlow sends duplicate content via both show_text AND message events
    if event_type == "message":
        return None  # Ignore - show_text already handles the response
    
    # Handle workflow events
    if event_type in ["start_of_llm", "end_of_llm"]:
        return None  # Skip these internal events
    
    if event_type == "start_of_agent":
        # Skip these workflow events - they're noise for the user
        return None
    
    if event_type == "end_of_agent":
        return None  # Skip end events
    
    if event_type == "end_of_workflow":
        return {"event": "done", "data": {}}
    
    if event_type == "error":
        return event  # Pass through errors
    
    # Skip other unhandled events
    return None

async def run_pipeline_stream(
    chat_id: str, 
    query: str, 
    conversation_history: Optional[List[Dict]] = None
) -> AsyncGenerator[dict, None]:
    """Run MiroFlow pipeline and stream properly formatted events"""
    
    history = conversation_history or []
    
    # Track sent message content to avoid duplicates
    sent_message_hashes: set = set()
    
    def get_content_hash(content: str) -> str:
        """Get a hash of content for deduplication (first 100 chars normalized)"""
        normalized = content.strip().lower()[:100]
        return normalized
    
    def is_duplicate_message(content: str) -> bool:
        """Check if this message content was already sent"""
        content_hash = get_content_hash(content)
        if content_hash in sent_message_hashes:
            return True
        sent_message_hashes.add(content_hash)
        return False
    
    # Try to initialize MiroFlow
    if not await init_miroflow_async():
        # Fallback: Use OpenAI directly with conversation history (faster)
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI()
            
            system_prompt = """You are Reasonflow, a helpful AI research assistant by Manaknight Digital. 
You help users by providing thoughtful, well-researched responses.
Be conversational and remember the context of the conversation.
Provide helpful, informative answers."""
            
            messages = [{"role": "system", "content": system_prompt}]
            messages.extend(history)
            
            # Use gpt-4.1-mini for speed (same as MiroFlow)
            response = await client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=messages,
                stream=True
            )
            
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield {
                        "event": "message",
                        "data": {"delta": {"content": chunk.choices[0].delta.content}}
                    }
            
            yield {"event": "done", "data": {"message_id": chat_id}}
            
        except Exception as e:
            yield {"event": "error", "data": {"error": f"Error: {str(e)}"}}
        
        return
    
    # Full MiroFlow pipeline
    from src.core.pipeline import execute_task_pipeline
    
    task_with_context = build_task_with_context(query, history)
    
    class StreamQueue:
        def __init__(self):
            self._queue = asyncio.Queue()
        
        async def put(self, item):
            await self._queue.put(item)
        
        async def get(self):
            return await self._queue.get()
    
    stream_queue = StreamQueue()
    
    async def run_pipeline():
        try:
            await execute_task_pipeline(
                cfg=_cfg,
                task_id=chat_id,
                task_description=task_with_context,
                task_file_name=None,
                main_agent_tool_manager=_main_agent_tool_manager,
                sub_agent_tool_managers=_sub_agent_tool_managers or {},
                output_formatter=_output_formatter,
                stream_queue=stream_queue,
                log_dir="logs/api",
                tool_definitions=_tool_definitions,
                sub_agent_tool_definitions={},
            )
        except Exception as e:
            await stream_queue.put({"event": "error", "data": {"error": str(e)}})
        finally:
            await stream_queue.put(None)
    
    task = asyncio.create_task(run_pipeline())
    
    while True:
        try:
            event = await asyncio.wait_for(stream_queue.get(), timeout=300)
            if event is None:
                break
            
            # Transform MiroFlow events to frontend format
            transformed = transform_miroflow_event(event)
            if transformed:
                # Deduplicate message events to avoid sending same content twice
                # MiroFlow sends the final response via show_text AND again as final answer
                if transformed.get("event") == "message":
                    content = transformed.get("data", {}).get("delta", {}).get("content", "")
                    if content and is_duplicate_message(content):
                        # Skip duplicate message content
                        continue
                
                yield transformed
                
        except asyncio.TimeoutError:
            yield {"event": "error", "data": {"error": "Timeout"}}
            break
    
    await task
