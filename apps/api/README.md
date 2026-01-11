# MiroThinker API

FastAPI backend for MiroThinker Web UI.

## Features

- 🔐 JWT-based authentication
- 💬 Chat management (CRUD)
- 📨 Message streaming with SSE
- 📁 File uploads
- 🧠 MiroFlow pipeline integration

## Prerequisites

- Python 3.10+
- MySQL 8.0+
- MiroFlow agent dependencies

## Quick Start

### 1. Create virtual environment

```bash
cd apps/api
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

Create a `.env` file:

```env
# Database
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=mirothinker

# JWT
JWT_SECRET=your-super-secret-jwt-key-change-this
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# API Keys (copy from miroflow-agent/.env)
OPENAI_API_KEY=your_openai_key
SERPER_API_KEY=your_serper_key
JINA_API_KEY=your_jina_key
E2B_API_KEY=your_e2b_key

# File uploads
UPLOAD_DIR=./uploads
MAX_FILE_SIZE_MB=10
```

### 4. Initialize database

```bash
python database/init_db.py
```

### 5. Run the server

```bash
uvicorn main:app --reload --port 8000
```

## API Endpoints

### Authentication
- `POST /auth/signup` - Create account
- `POST /auth/login` - Login
- `POST /auth/refresh` - Refresh token
- `GET /auth/me` - Get current user

### Chats
- `GET /chats` - List all chats
- `POST /chats` - Create chat
- `GET /chats/{id}` - Get chat
- `PATCH /chats/{id}` - Update chat
- `DELETE /chats/{id}` - Delete chat
- `POST /chats/{id}/copy` - Duplicate chat

### Messages
- `GET /chats/{id}/messages` - List messages
- `POST /chats/{id}/messages/stream` - Send message (SSE stream)

### Files
- `POST /chats/{id}/files` - Upload files
- `GET /chats/{id}/files` - List files
- `DELETE /chats/{id}/files/{file_id}` - Delete file

## Project Structure

```
apps/api/
├── database/
│   ├── __init__.py
│   ├── connection.py      # Connection pooling
│   ├── init_db.py         # Database initialization
│   └── schema.sql         # SQL schema
├── routes/
│   ├── __init__.py
│   ├── auth_routes.py     # Authentication
│   ├── chat_routes.py     # Chat CRUD
│   ├── file_routes.py     # File uploads
│   └── message_routes.py  # Message streaming
├── auth.py                # JWT & password utils
├── config.py              # Settings
├── main.py                # FastAPI app
├── models.py              # Pydantic models
├── pipeline_integration.py # MiroFlow integration
└── requirements.txt
```

