import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.logging import setup_logging, logger
from app.api.router import api_router
from app.repositories import get_repository_container
from app.services.incident_service import IncidentService


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging()
    logger.info("Starting OpsGenie-Lite Incident Triage Engine...")
    repo = await get_repository_container()
    
    # Auto-seed synthetic dataset if repository is empty
    incident_service = IncidentService(repo)
    await incident_service.seed_data_if_empty()
    logger.info("OpsGenie-Lite initialization complete and ready to serve requests.")
    
    yield
    
    # Shutdown
    logger.info("Shutting down OpsGenie-Lite...")


app = FastAPI(
    title="OpsGenie-Lite API",
    description="Agentic AI Assistant for Data Center Incident Triage and Telemetry Correlation",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
origins = settings.cors_origin_list
if "*" not in origins and "http://localhost:5173" not in origins:
    origins.append("http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins else ["*"],
    allow_origin_regex=r"https://.*\.vercel\.app" if settings.is_serverless_inline or settings.APP_ENV == "production" else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_serverless_seeded = False
_seed_lock = asyncio.Lock()


@app.middleware("http")
async def ensure_serverless_seed(request: Request, call_next):
    global _serverless_seeded
    if settings.is_serverless_inline and not _serverless_seeded and request.url.path.startswith("/api/"):
        async with _seed_lock:
            if not _serverless_seeded:
                repo = await get_repository_container()
                await IncidentService(repo).seed_data_if_empty()
                _serverless_seeded = True
    return await call_next(request)

# Include v1 API routes
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "service": "OpsGenie-Lite Incident Triage Engine",
        "docs": "/docs",
        "health": "/api/v1/health",
        "version": "1.0.0"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global unhandled exception on {request.method} {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred while processing the incident request."}
    )
