#!/usr/bin/env python3
"""
Database initialization script for MiroThinker (PostgreSQL)
Run this to create all required tables
"""

import os
from urllib.parse import urlparse
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def get_db_config():
    """Get database configuration from environment"""
    DATABASE_URL = os.getenv("DB_URL", "")
    
    if DATABASE_URL:
        parsed = urlparse(DATABASE_URL)
        return {
            "host": parsed.hostname,
            "port": parsed.port or 5432,
            "user": parsed.username,
            "password": parsed.password,
            "database": parsed.path[1:],
        }
    else:
        return {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": int(os.getenv("DB_PORT", 5432)),
            "user": os.getenv("DB_USER", "postgres"),
            "password": os.getenv("DB_PASSWORD", ""),
            "database": os.getenv("DB_NAME", "mirothinker"),
        }

def init_database():
    """Initialize the database with schema"""
    config = get_db_config()
    
    print(f"🔧 Connecting to PostgreSQL at {config['host']}:{config['port']}...")
    
    try:
        conn = psycopg2.connect(**config)
        conn.autocommit = True
        cursor = conn.cursor()
        
        tables = [
            # Users table
            """
            CREATE TABLE IF NOT EXISTS users (
                id VARCHAR(36) PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                name VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            # Chats table
            """
            CREATE TABLE IF NOT EXISTS chats (
                id VARCHAR(36) PRIMARY KEY,
                user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title VARCHAR(255) DEFAULT 'New Chat',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_running BOOLEAN DEFAULT FALSE
            )
            """,
            # Messages table
            """
            CREATE TABLE IF NOT EXISTS messages (
                id VARCHAR(36) PRIMARY KEY,
                chat_id VARCHAR(36) NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                role VARCHAR(20) NOT NULL,
                content TEXT NOT NULL,
                thinking_content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            # Files table
            """
            CREATE TABLE IF NOT EXISTS files (
                id VARCHAR(36) PRIMARY KEY,
                chat_id VARCHAR(36) NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                message_id VARCHAR(36) REFERENCES messages(id) ON DELETE SET NULL,
                filename VARCHAR(255) NOT NULL,
                original_name VARCHAR(255) NOT NULL,
                file_path VARCHAR(500) NOT NULL,
                file_size INT,
                mime_type VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            # Tool calls table (chat_id for initial insert, message_id updated later)
            """
            CREATE TABLE IF NOT EXISTS tool_calls (
                id VARCHAR(36) PRIMARY KEY,
                chat_id VARCHAR(36) NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                message_id VARCHAR(36) REFERENCES messages(id) ON DELETE CASCADE,
                tool_name VARCHAR(100) NOT NULL,
                tool_input TEXT,
                tool_output TEXT,
                status VARCHAR(20) DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            # Sessions table
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id VARCHAR(36) PRIMARY KEY,
                user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                refresh_token VARCHAR(500) NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        ]
        
        table_names = ['users', 'chats', 'messages', 'files', 'tool_calls', 'sessions']
        
        for i, table_sql in enumerate(tables):
            print(f"   Creating table '{table_names[i]}'...")
            try:
                cursor.execute(table_sql)
            except Exception as e:
                if "already exists" not in str(e).lower():
                    print(f"   Warning: {e}")
        
        # Create indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_chats_user_id ON chats(user_id)",
            "CREATE INDEX IF NOT EXISTS idx_messages_chat_id ON messages(chat_id)",
            "CREATE INDEX IF NOT EXISTS idx_files_chat_id ON files(chat_id)",
            "CREATE INDEX IF NOT EXISTS idx_tool_calls_chat_id ON tool_calls(chat_id)",
            "CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)",
        ]
        
        print("   Creating indexes...")
        for idx in indexes:
            try:
                cursor.execute(idx)
            except Exception as e:
                pass  # Index might already exist
        
        # Verify tables
        cursor.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        created_tables = [row[0] for row in cursor.fetchall()]
        
        print("\n✅ Database initialized successfully!")
        print(f"   Host: {config['host']}")
        print(f"   Database: {config['database']}")
        print(f"   Tables: {', '.join(created_tables)}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        raise
    finally:
        if 'conn' in locals():
            cursor.close()
            conn.close()

if __name__ == "__main__":
    init_database()
