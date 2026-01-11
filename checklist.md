# MiroThinker Web UI - Setup Checklist

## ✅ Completed

### Backend (FastAPI)
- [x] Database schema (users, chats, messages, files, tool_calls, sessions)
- [x] Database connection with connection pooling
- [x] User authentication (signup, login, JWT tokens)
- [x] Chat CRUD operations (create, list, update, delete, copy)
- [x] Message routes with streaming support
- [x] File upload handling
- [x] MiroFlow pipeline integration

### Frontend (Next.js)
- [x] Project setup (TypeScript, Tailwind CSS)
- [x] Zustand state management
- [x] API client with auth
- [x] Login page
- [x] Signup page
- [x] Collapsible sidebar with chat history
- [x] Chat management (rename, delete, duplicate)
- [x] Main chat interface
- [x] Message rendering with Markdown/code highlighting
- [x] Chat input with file upload
- [x] Thinking panel (real-time tool calls)
- [x] Task running state UI

---

## 🚀 How to Run

### Step 1: Set up MySQL Database

Make sure MySQL is running, then:

```bash
cd /Users/ikehi/Desktop/MiroThinker/apps/api

# Create .env file with your database credentials
cp .env.example .env
# Edit .env with your MySQL credentials

# Initialize the database
python database/init_db.py
```

### Step 2: Start the Backend

```bash
cd /Users/ikehi/Desktop/MiroThinker/apps/api

# Create virtual environment (if not done)
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload --port 8000
```

### Step 3: Start the Frontend

```bash
cd /Users/ikehi/Desktop/MiroThinker/apps/web

# Install dependencies
npm install

# Create .env.local
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local

# Run development server
npm run dev
```

### Step 4: Open in Browser

Go to http://localhost:3000

1. Create an account (signup)
2. Start a new chat
3. Ask anything!

---

## 📝 Notes

- The API server runs on port 8000
- The web UI runs on port 3000
- Make sure your OpenAI API key is set in the miroflow-agent `.env`
- The thinking panel shows real-time tool calls as they happen
- Files uploaded to a chat are only available in that chat
