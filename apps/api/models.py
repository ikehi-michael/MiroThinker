"""Pydantic models for API requests/responses"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel

# Chat models
class ChatCreate(BaseModel):
    title: Optional[str] = "New Chat"

class ChatUpdate(BaseModel):
    title: Optional[str] = None

class ChatResponse(BaseModel):
    id: str
    user_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    is_running: bool

class ChatListResponse(BaseModel):
    chats: List[ChatResponse]

# Message models
class MessageCreate(BaseModel):
    content: str
    file_ids: Optional[List[str]] = None

class MessageResponse(BaseModel):
    id: str
    chat_id: str
    role: str
    content: str
    thinking_content: Optional[str]
    created_at: datetime

class MessagesListResponse(BaseModel):
    messages: List[MessageResponse]

# Tool call models (for thinking process)
class ToolCallResponse(BaseModel):
    id: str
    chat_id: str
    message_id: Optional[str]  # Can be NULL initially
    tool_name: str
    tool_input: Optional[str]
    tool_output: Optional[str]
    status: str
    created_at: datetime

# File models
class FileResponse(BaseModel):
    id: str
    chat_id: str
    filename: str
    original_name: str
    file_size: Optional[int]
    mime_type: Optional[str]
    created_at: datetime

class FileUploadResponse(BaseModel):
    files: List[FileResponse]

# Stream event models
class StreamEvent(BaseModel):
    event: str
    data: dict

