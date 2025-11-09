"""Run the voice cloning web service."""

import uvicorn

if __name__ == "__main__":
    print("🚀 Starting Voice Cloning Web Service...")
    print("=" * 60)

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
