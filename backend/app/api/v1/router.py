from fastapi import APIRouter

from app.api.v1.endpoints.assessments_v2 import router as assessments_router


api_router = APIRouter()


api_router.include_router(
    assessments_router,
    tags=["Assessments"]
)