from fastapi import APIRouter, Depends

from ..repository import repository
from ..schemas import AIProviderCatalogEntry
from .auth import current_user

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/providers", response_model=list[AIProviderCatalogEntry])
async def list_ai_providers(_=Depends(current_user)) -> list[AIProviderCatalogEntry]:
    return repository.list_ai_providers()
