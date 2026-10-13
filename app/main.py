"""FastAPI application entry point for the AI Digital Twin backend."""
import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.db import init_db
from app.routers import admin, auth, billing, businesses, forecast, optimize, query, simulate

# Load .env (repo root) before anything reads os.getenv. Silent if absent.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="AI Digital Twin API",
    description="REST API for the AI Digital Twin for Small Businesses.",
    version=__version__,
)

# Free-tier deploys: frontend on Vercel, backend on Render → permissive CORS for demo.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


app.include_router(admin.router)
app.include_router(auth.router)
app.include_router(billing.router)
app.include_router(businesses.router)
app.include_router(forecast.router)
app.include_router(simulate.router)
app.include_router(optimize.router)
app.include_router(query.router)


@app.get("/api/health", tags=["health"])
def health() -> dict:
    return {"status": "ok", "version": __version__}