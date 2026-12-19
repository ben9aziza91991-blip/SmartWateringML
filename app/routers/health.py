from fastapi import APIRouter

from services.prediction import model_is_configured

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, bool]:
    return {"status": True, "model_configured": model_is_configured()}
