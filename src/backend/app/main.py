from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.backend.app.api.auth import router as auth_router
from src.backend.app.schemas.main import RootResponse
from src.backend.app.core.config import settings # Keep settings for CORS
from supabase import create_client


app = FastAPI(title="AI Teacher API")

# The Supabase client is still needed for authentication
app.state.supabase_client = create_client(
    supabase_url=settings.SUPABASE_URL, 
    supabase_key=settings.SUPABASE_ANON_KEY
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/v1")

from src.backend.app.api.assessment import router as assessment_router
from src.backend.app.api.assessment_flow import router as assessment_flow_router
app.include_router(assessment_router, prefix="/api/v1")
app.include_router(assessment_flow_router, prefix="/api/v1/assessment/flow")

@app.get("/", response_model=RootResponse, tags=["Root"])
def read_root() -> RootResponse:
    return RootResponse(hello="World")
