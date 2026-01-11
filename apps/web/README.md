# MiroThinker Web UI

A modern, clean Next.js frontend for MiroThinker Research Agent.

## Features

- 🔐 **User Authentication** - Signup, login, and session management
- 💬 **Chat Interface** - ChatGPT-style back-and-forth conversations
- 📂 **File Uploads** - Attach files to chats for context
- 🧠 **Thinking Panel** - Real-time view of the AI's tool calls and reasoning
- 📝 **Chat Management** - Create, rename, delete, and duplicate chats
- 📱 **Collapsible Sidebar** - Toggle the chat history panel

## Prerequisites

- Node.js 18+
- pnpm, npm, or yarn
- MySQL database (for the backend)
- Python 3.10+ (for the API server)

## Quick Start

### 1. Install dependencies

```bash
cd apps/web
npm install
```

### 2. Set up environment

Create a `.env.local` file:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Set up the backend

```bash
cd ../api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up database (edit .env first with your MySQL credentials)
python database/init_db.py

# Start the API server
python main.py
```

### 4. Start the frontend

```bash
cd ../web
npm run dev
```

Open http://localhost:3000 in your browser.

## Project Structure

```
apps/web/
├── src/
│   ├── app/
│   │   ├── chat/          # Main chat page
│   │   ├── login/         # Login page
│   │   ├── signup/        # Signup page
│   │   ├── globals.css    # Global styles
│   │   ├── layout.tsx     # Root layout
│   │   └── page.tsx       # Landing/redirect page
│   ├── components/
│   │   ├── ChatInput.tsx      # Message input with file upload
│   │   ├── ChatMessage.tsx    # Individual message component
│   │   ├── Sidebar.tsx        # Collapsible chat history sidebar
│   │   └── ThinkingPanel.tsx  # Tool calls/thinking process panel
│   └── lib/
│       ├── api.ts         # API client functions
│       └── store.ts       # Zustand state management
├── package.json
├── tailwind.config.ts
└── tsconfig.json
```

## Design Decisions

- **Zustand** for state management - Simple, no boilerplate
- **Tailwind CSS** for styling - Utility-first, consistent design
- **Lucide React** for icons - Clean, consistent icon set
- **React Markdown** for message rendering - Supports code blocks, links, etc.
- **Server-Sent Events** for streaming - Real-time response updates

## Color Scheme

The UI uses a teal/turquoise primary color (`#0d9488`) with a neutral gray surface palette, creating a professional yet modern feel similar to the screenshot reference.

