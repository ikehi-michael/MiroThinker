"""File upload routes"""
import uuid
import os
import aiofiles
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from typing import List
from auth import get_current_user
from models import FileResponse, FileUploadResponse
from database.connection import get_db, get_cursor
from config import settings

router = APIRouter(prefix="/chats/{chat_id}/files", tags=["Files"])

# Ensure upload directory exists
os.makedirs(settings.upload_dir, exist_ok=True)

@router.post("", response_model=FileUploadResponse)
async def upload_files(
    chat_id: str,
    files: List[UploadFile] = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload files to a chat"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        
        # Verify chat ownership
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Chat not found")
    
    uploaded_files = []
    
    for file in files:
        # Check file size
        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)
        
        if size > settings.max_file_size_mb * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail=f"File {file.filename} exceeds maximum size of {settings.max_file_size_mb}MB"
            )
        
        # Generate unique filename
        file_id = str(uuid.uuid4())
        ext = os.path.splitext(file.filename)[1]
        stored_filename = f"{file_id}{ext}"
        file_path = os.path.join(settings.upload_dir, stored_filename)
        
        # Save file
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        # Save to database
        with get_db() as conn:
            cursor = get_cursor(conn)
            cursor.execute(
                """INSERT INTO files 
                   (id, chat_id, filename, original_name, file_path, file_size, mime_type) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (file_id, chat_id, stored_filename, file.filename, 
                 file_path, size, file.content_type)
            )
            conn.commit()
            
            cursor.execute("SELECT * FROM files WHERE id = %s", (file_id,))
            file_record = cursor.fetchone()
        
        uploaded_files.append(FileResponse(**file_record))
    
    return FileUploadResponse(files=uploaded_files)

@router.get("", response_model=FileUploadResponse)
async def list_files(
    chat_id: str,
    current_user: dict = Depends(get_current_user)
):
    """List all files in a chat"""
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
            "SELECT * FROM files WHERE chat_id = %s ORDER BY created_at DESC",
            (chat_id,)
        )
        files = cursor.fetchall()
    
    return FileUploadResponse(files=[FileResponse(**f) for f in files])

@router.delete("/{file_id}")
async def delete_file(
    chat_id: str,
    file_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a file"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        
        # Verify chat ownership
        cursor.execute(
            "SELECT * FROM chats WHERE id = %s AND user_id = %s",
            (chat_id, current_user["id"])
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Chat not found")
        
        # Get file info
        cursor.execute("SELECT * FROM files WHERE id = %s AND chat_id = %s", (file_id, chat_id))
        file_record = cursor.fetchone()
        
        if not file_record:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Delete physical file
        if os.path.exists(file_record["file_path"]):
            os.remove(file_record["file_path"])
        
        # Delete from database
        cursor.execute("DELETE FROM files WHERE id = %s", (file_id,))
        conn.commit()
    
    return {"message": "File deleted"}

