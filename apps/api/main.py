"""Reasonflow API Server"""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.auth_routes import router as auth_router
from routes.chat_routes import router as chat_router
from routes.message_routes import router as message_router
from routes.file_routes import router as file_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize MiroFlow on startup for faster first response"""
    print("🚀 Starting Reasonflow API...")
    
    # Pre-initialize MiroFlow in background
    from pipeline_integration import init_miroflow_async
    
    print("⏳ Pre-loading MiroFlow agent (this may take a few seconds)...")
    success = await init_miroflow_async()
    
    if success== True:
        print("✅ MiroFlow ready! First message will be fast.")
    else:
        print("⚠️  MiroFlow not available, using fallback mode.")
    
    yield  # App runs here
    
    print("👋 Shutting down Reasonflow API...")


app = FastAPI(
    title="Reasonflow API",
    description="API for Reasonflow Research Agent",
    version="1.0.0",
    lifespan=lifespan  # Add lifespan handler
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(message_router)
app.include_router(file_router)

@app.get("/")
async def root():
    return {"message": "Reasonflow API", "version": "1.0.0"}

@app.get("/health")
async def health():
    from pipeline_integration import _hydra_initialized, _init_error
    return {
        "status": "healthy",
        "miroflow_ready": _hydra_initialized,
        "miroflow_error": _init_error
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

