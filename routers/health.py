from fastapi import APIRouter, status

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", summary="Health check")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
