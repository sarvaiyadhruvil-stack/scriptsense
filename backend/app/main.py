from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.api import auth, uploads, reports, teacher, admin, writing_profile, analysis_v2
from app.core.database import connect_to_mongo, close_mongo_connection
import asyncio

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect to MongoDB
    await connect_to_mongo()
    try:
        from app.core.database import get_database
        purged = await analysis_v2.purge_expired(await get_database())
        if purged:
            print(f"Retention: purged {purged} expired v2 documents")
    except Exception as e:
        print(f"Retention purge failed: {e}")
    
    # Warm up transformer models in a non-blocking background task
    # to avoid locking startup checks in containerized deployments
    def warm_up_models():
        try:
            from app.services.transformer_service import get_primary_classifier
            from app.services.perplexity_service import get_gpt2_model
            print("Warming up models on startup...")
            get_primary_classifier()
            get_gpt2_model()
            print("Model warm up complete.")
        except Exception as e:
            print(f"Model warm-up error: {e}")
            
    asyncio.get_event_loop().run_in_executor(None, warm_up_models)
    
    yield
    
    # Disconnect from MongoDB
    await close_mongo_connection()

from app.core.exceptions import ScriptSenseError
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI(title="ScriptSense — AI Writing Intelligence Platform API", version="1.0.0", lifespan=lifespan)

@app.exception_handler(ScriptSenseError)
async def script_sense_error_handler(request, exc: ScriptSenseError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message, "code": exc.code, "detail": exc.detail}
    )

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc: StarletteHTTPException):
    code = "UNKNOWN_ERROR"
    if exc.status_code == 401:
        code = "AUTH_UNAUTHORIZED"
    elif exc.status_code == 403:
        code = "AUTH_FORBIDDEN"
    elif exc.status_code == 404:
        code = "NOT_FOUND"
    
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": str(exc.detail), "code": code, "detail": str(exc.detail)}
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "An unexpected error occurred", "code": "INTERNAL_SERVER_ERROR", "detail": str(exc)}
    )

# Allow CORS for local frontend development (Port 5173/5174/etc)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production envs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Route registration
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(uploads.router, prefix="/api/uploads", tags=["Uploads"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(teacher.router, prefix="/api/teacher", tags=["Teacher"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(writing_profile.router, prefix="/api/profile", tags=["Writing Profile"])
app.include_router(analysis_v2.router, prefix="/api/v2", tags=["Analysis v2"])

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "message": "ScriptSense Core API is online."}
