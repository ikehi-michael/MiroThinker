"""Message routes with streaming support"""
import uuid
import json
import asyncio
from typing import AsyncGenerator, List
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from auth import get_current_user
from models import MessageCreate, MessageResponse, MessagesListResponse, ToolCallResponse
from database.connection import get_db, get_cursor

router = APIRouter(prefix="/chats/{chat_id}/messages", tags=["Messages"])

@router.get("", response_model=MessagesListResponse)
async def list_messages(
    chat_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get all messages for a chat"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        
        # Verify chat ownership
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Chat not found")
        
        cursor.execute(
            "SELECT * FROM messages WHERE chat_id = %s ORDER BY created_at ASC",
            (chat_id,)
        )
        messages = cursor.fetchall()
    
    return MessagesListResponse(messages=[MessageResponse(**msg) for msg in messages])

def get_conversation_history(chat_id: str) -> List[dict]:
    """Get conversation history for a chat"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute(
            "SELECT role, content FROM messages WHERE chat_id = %s ORDER BY created_at ASC",
            (chat_id,)
        )
        messages = cursor.fetchall()
    
    # Format for LLM
    return [{"role": msg["role"], "content": msg["content"]} for msg in messages]

@router.post("/stream")
async def send_message_stream(
    chat_id: str,
    message: MessageCreate,
    current_user: dict = Depends(get_current_user)
):
    """Send a message and stream the response with thinking process"""
    
    # Verify chat ownership and check if running
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        chat = cursor.fetchone()
        
        if not chat:
            raise HTTPException(status_code=404, detail="Chat not found")
        
        if chat["is_running"]:
            raise HTTPException(
                status_code=400, 
                detail="A task is already running in this chat"
            )
        
        # Mark chat as running
        cursor.execute("UPDATE chats SET is_running = TRUE WHERE id = %s", (chat_id,))
        
        # Save user message
        user_msg_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT INTO messages (id, chat_id, role, content) VALUES (%s, %s, %s, %s)",
            (user_msg_id, chat_id, "user", message.content)
        )
        conn.commit()
    
    # Get full conversation history (including the new user message)
    conversation_history = get_conversation_history(chat_id)
    
    async def generate_response() -> AsyncGenerator[str, None]:
        """Stream response from MiroFlow pipeline"""
        assistant_msg_id = str(uuid.uuid4())
        thinking_parts = []
        response_parts = []
        tool_call_ids: List[str] = []
        
        try:
            from pipeline_integration import run_pipeline_stream
            
            # Pass full conversation history
            async for event in run_pipeline_stream(chat_id, message.content, conversation_history):
                event_type = event.get("event")
                data = event.get("data", {})
                
                if event_type == "thinking":
                    # Thinking/reasoning content
                    thinking_content = data.get("content", "")
                    if thinking_content:
                        thinking_parts.append({"content": thinking_content})
                        yield f"data: {json.dumps({'event': 'thinking', 'data': {'content': thinking_content}})}\n\n"
                
                elif event_type == "tool_call":
                    tool_call_id = str(uuid.uuid4())
                    tool_call_ids.append(tool_call_id)
                    
                    tool_info = {
                        "tool_name": data.get("tool_name", "unknown"),
                        "tool_input": data.get("tool_input"),
                    }
                    thinking_parts.append(tool_info)
                    
                    with get_db() as conn:
                        cursor = get_cursor(conn)
                        cursor.execute(
                            """INSERT INTO tool_calls 
                               (id, chat_id, tool_name, tool_input, status) 
                               VALUES (%s, %s, %s, %s, %s)""",
                            (tool_call_id, chat_id,
                             data.get("tool_name", "unknown"),
                             json.dumps(data.get("tool_input")),
                             "running")
                        )
                        conn.commit()
                    
                    yield f"data: {json.dumps({'event': 'tool_call', 'data': {'id': tool_call_id, **tool_info}})}\n\n"
                
                elif event_type == "tool_result":
                    tc_id = data.get("id")
                    if tc_id:
                        with get_db() as conn:
                            cursor = get_cursor(conn)
                            cursor.execute(
                                """UPDATE tool_calls 
                                   SET tool_output = %s, status = %s 
                                   WHERE id = %s""",
                                (json.dumps(data.get("result")),
                                 "error" if data.get("error") else "completed",
                                 tc_id)
                            )
                            conn.commit()
                    
                    yield f"data: {json.dumps(event)}\n\n"
                
                elif event_type == "message":
                    delta = data.get("delta", {}).get("content", "")
                    if delta:
                        response_parts.append(delta)
                        yield f"data: {json.dumps(event)}\n\n"
                
                elif event_type == "summary":
                    # Final summary/answer
                    summary = data.get("content", "")
                    response_parts = [summary]  # Replace with summary
                    yield f"data: {json.dumps({'event': 'message', 'data': {'delta': {'content': summary}}})}\n\n"
                
                else:
                    yield f"data: {json.dumps(event)}\n\n"
            
            # Save assistant message
            final_content = "".join(response_parts)
            with get_db() as conn:
                cursor = get_cursor(conn)
                cursor.execute(
                    """INSERT INTO messages 
                       (id, chat_id, role, content, thinking_content) 
                       VALUES (%s, %s, %s, %s, %s)""",
                    (assistant_msg_id, chat_id, "assistant",
                     final_content,
                     json.dumps(thinking_parts) if thinking_parts else None)
                )
                
                # Update tool calls with message_id
                for tc_id in tool_call_ids:
                    cursor.execute(
                        "UPDATE tool_calls SET message_id = %s WHERE id = %s",
                        (assistant_msg_id, tc_id)
                    )
                
                cursor.execute("UPDATE chats SET is_running = FALSE WHERE id = %s", (chat_id,))
                conn.commit()
            
            yield f"data: {json.dumps({'event': 'done', 'data': {'message_id': assistant_msg_id}})}\n\n"
            
        except Exception as e:
            with get_db() as conn:
                cursor = get_cursor(conn)
                cursor.execute("UPDATE chats SET is_running = FALSE WHERE id = %s", (chat_id,))
                conn.commit()
            
            yield f"data: {json.dumps({'event': 'error', 'data': {'error': str(e)}})}\n\n"
    
    return StreamingResponse(
        generate_response(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

@router.get("/{message_id}/tool-calls")
async def get_tool_calls(
    chat_id: str,
    message_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get tool calls (thinking process) for a message"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Chat not found")
        
        cursor.execute(
            "SELECT * FROM tool_calls WHERE message_id = %s ORDER BY created_at ASC",
            (message_id,)
        )
        tool_calls = cursor.fetchall()
    
    return {"tool_calls": [ToolCallResponse(**tc) for tc in tool_calls]}
