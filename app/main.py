"""Main FastAPI application for voice cloning service."""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path

from app.api import routes


# Create FastAPI app
app = FastAPI(
    title="Voice Cloning API",
    description="AI-powered voice cloning and singer voice replacement in songs",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(routes.router, prefix="/api", tags=["api"])

# Serve static files (frontend)
static_path = Path(__file__).parent / "static"
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


@app.get("/")
async def serve_frontend():
    """Serve the frontend HTML."""
    index_path = static_path / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    else:
        return {
            "message": "Voice Cloning API",
            "docs": "/docs",
            "api": "/api"
        }


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    # Create necessary directories
    Path("uploads").mkdir(exist_ok=True)
    Path("outputs").mkdir(exist_ok=True)
    Path("models/checkpoints").mkdir(parents=True, exist_ok=True)
    Path("models/pretrained").mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("🎵 Voice Cloning Service Started")
    print("=" * 60)
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🌐 Frontend: http://localhost:8000")
    print("🔧 API Base: http://localhost:8000/api")
    print("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    print("\n👋 Voice Cloning Service Stopped")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
