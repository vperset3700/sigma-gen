from fastapi import FastAPI, Request
from routes.file_upload import upload_router
from routes.text_ttp import text_ttp_router
from fastapi.middleware.cors import CORSMiddleware
import logging
import time
from config import LOGGING_CONFIG

logging.config.dictConfig(LOGGING_CONFIG)
app_logger = logging.getLogger(__name__)

# --- FastAPI Application Instance ---
app = FastAPI(
    title="AHTI Sigma Gen API",
    version="0.1.0"
)

# --- CORS Middleware ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000", 
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "*"  # Allow all origins for development - remove in production
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# --- Request Logging Middleware ---
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    client_ip = request.client.host if request.client else "unknown"
    
    app_logger.info(f"🌐 Request: {request.method} {request.url} from {client_ip}")
    app_logger.info(f"📋 Headers: {dict(request.headers)}")
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    app_logger.info(f"📤 Response: {response.status_code} for {request.method} {request.url.path} - {process_time:.3f}s")
    
    return response

# --- Application Events ---
@app.on_event("startup")
async def startup_event():
    app_logger.info("🚀 ATHI Sigma Gen API is starting up...")
    app_logger.info("✅ API startup completed successfully")

@app.on_event("shutdown")
async def shutdown_event():
    app_logger.info("🛑 ATHI Sigma Gen API is shutting down...")
    app_logger.info("✅ API shutdown completed")

# Registre de la route d'upload
app.include_router(upload_router, prefix="/upload", tags=["upload"])

# Registre de la route text TTP
app.include_router(text_ttp_router, prefix="/text-ttp", tags=["text-ttp"])

# --- Simple Root Endpoint ---
@app.get("/", tags=["Root"])
async def read_root_status():
    app_logger.info("Root endpoint '/' was called.")
    return {"status": "API is running", "message": "Welcome to the ATHI Sigma Gen API!", "version": "0.1.0"}

# --- Health Check Endpoint ---
@app.get("/health", tags=["Health"])
async def health_check():
    app_logger.debug("Health check endpoint called")
    return {"status": "healthy", "timestamp": time.time()}

# --- CORS Test Endpoint ---
@app.get("/cors-test", tags=["CORS"])
async def cors_test():
    app_logger.info("CORS test endpoint called")
    return {"message": "CORS is working!", "timestamp": time.time()}