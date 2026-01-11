"""Chat routes"""
import uuid
from typing import List
from fastapi import APIRouter, HTTPException, Depends, status
from auth import get_current_user
from models import ChatCreate, ChatUpdate, ChatResponse, ChatListResponse
from database.connection import get_db, get_cursor

router = APIRouter(prefix="/chats", tags=["Chats"])

@router.get("", response_model=ChatListResponse)
async def list_chats(current_user: dict = Depends(get_current_user)):
    """Get all chats for the current user"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute(
            "SELECT * FROM chats WHERE user_id = %s ORDER BY updated_at DESC",
            (current_user["id"],)
        )
        chats = cursor.fetchall()
    
    return ChatListResponse(chats=[ChatResponse(**chat) for chat in chats])

@router.post("", response_model=ChatResponse)
async def create_chat(
    chat_data: ChatCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new chat"""
    chat_id = str(uuid.uuid4())
    
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute(
            "INSERT INTO chats (id, user_id, title) VALUES (%s, %s, %s)",
            (chat_id, current_user["id"], chat_data.title)
        )
        conn.commit()
        
        cursor.execute("SELECT * FROM chats WHERE id = %s", (chat_id,))
        chat = cursor.fetchone()
    
    return ChatResponse(**chat)

@router.get("/{chat_id}", response_model=ChatResponse)
async def get_chat(
    chat_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific chat"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        chat = cursor.fetchone()
    
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    return ChatResponse(**chat)

@router.patch("/{chat_id}", response_model=ChatResponse)
async def update_chat(
    chat_id: str,
    chat_data: ChatUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update a chat (rename)"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        
        # Verify ownership
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Chat not found")
        
        if chat_data.title:
            cursor.execute(
                "UPDATE chats SET title = %s WHERE id = %s",
                (chat_data.title, chat_id)
            )
            conn.commit()
        
        cursor.execute("SELECT * FROM chats WHERE id = %s", (chat_id,))
        chat = cursor.fetchone()
    
    return ChatResponse(**chat)

@router.delete("/{chat_id}")
async def delete_chat(
    chat_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a chat"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        
        # Verify ownership
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Chat not found")
        
        cursor.execute("DELETE FROM chats WHERE id = %s", (chat_id,))
        conn.commit()
    
    return {"message": "Chat deleted"}

@router.post("/{chat_id}/copy", response_model=ChatResponse)
async def copy_chat(
    chat_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Copy a chat with all its messages"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        
        # Get original chat
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        original = cursor.fetchone()
        
        if not original:
            raise HTTPException(status_code=404, detail="Chat not found")
        
        # Create new chat
        new_chat_id = str(uuid.uuid4())
        cursor.execute(
            "INSERT INTO chats (id, user_id, title) VALUES (%s, %s, %s)",
            (new_chat_id, current_user["id"], f"{original['title']} (Copy)")
        )
        
        # Copy messages
        cursor.execute("SELECT * FROM messages WHERE chat_id = %s", (chat_id,))
        messages = cursor.fetchall()
        
        for msg in messages:
            new_msg_id = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO messages (id, chat_id, role, content, thinking_content) VALUES (%s, %s, %s, %s, %s)",
                (new_msg_id, new_chat_id, msg["role"], msg["content"], msg.get("thinking_content"))
            )
        
        conn.commit()
        
        cursor.execute("SELECT * FROM chats WHERE id = %s", (new_chat_id,))
        new_chat = cursor.fetchone()
    
    return ChatResponse(**new_chat)

