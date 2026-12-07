"""
FastAPI Application - SQL + RAG Data Analyst Bot.

Main entry point for the REST API.
"""

from contextlib import asynccontextmanager
import logging
import os
from typing import Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from src.utils.monitoring import configure_tracing, shutdown_tracing

from src.agent.graph import create_analyst_agent
from src.models.config import get_settings
from src.models.schemas import FinalResponse, QueryRequest

# Global agent instance
agent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown."""
    global agent
    # Startup
    print("Starting SQL + RAG Data Analyst Bot...")
    settings = get_settings()
    print(f"Environment: {settings.app_env}")
    print(f"LLM Provider: {settings.llm_provider}")

    # Initialize agent
    configure_tracing()
    agent = create_analyst_agent()
    print("Agent initialized successfully")

    try:
        yield
    finally:
        shutdown_tracing()
        print("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="SQL + RAG Data Analyst Bot",
    description="AI-powered data analyst with RAG and Text-to-SQL",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# API Endpoints
# ============================================================================


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "name": "SQL + RAG Data Analyst Bot",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
async def health() -> Dict[str, str]:
    """Health check endpoint."""
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    return {"status": "healthy"}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/query", response_model=FinalResponse)
def query(request: QueryRequest) -> FinalResponse:
    """
    Process a natural language query.

    Args:
        request: Query request with question and user_id

    Returns:
        Final response with answer, SQL, and transparency info
    """
    global agent

    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")

    try:
        # Invoke agent
        result = agent.invoke(request.model_dump())

        # Extract response
        response = result.get("response")
        if response is None:
            raise HTTPException(
                status_code=500, detail="Agent failed to generate response"
            )

        return response

    except HTTPException:
        raise
    except Exception:
        logging.error("Query processing failed")
        raise HTTPException(status_code=500, detail="Query processing failed")


# Audit logs are local-only until authenticated access is implemented.

# ============================================================================
# Entry Point
# ============================================================================


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=(settings.app_env == "development"),
        log_level=settings.log_level.lower(),
    )
