from fastapi import APIRouter


router = APIRouter(
    prefix="/health",
    tags=["Health"]
)


@router.get("/")
async def health_check():

    return {

        "status": "healthy",

        "service": "AI Assessment Extraction and Answer Mapping API"
    }