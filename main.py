"""Root launcher for CropSense Full-Stack Server (FastAPI + Random Forest + MySQL)."""

from __future__ import annotations

import uvicorn

from backend.app import app  # re-exported so `uvicorn main:app` works from project root

if __name__ == "__main__":
    print("\nStarting CropSense Full-Stack Server (FastAPI + Random Forest + MySQL)...")
    print("Web App:  http://127.0.0.1:8000")
    print("API Docs: http://127.0.0.1:8000/docs")
    print("Health:   http://127.0.0.1:8000/health\n")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
