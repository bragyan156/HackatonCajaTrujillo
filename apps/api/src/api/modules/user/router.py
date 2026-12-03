from typing import Annotated

from fastapi import APIRouter, Depends

from api.deps import get_principal
from api.modules.user import controller
from api.modules.user.schemas import MeOut
from api.schemas import ERROR_RESPONSES, DataResponse
from core.modules.auth import Principal

router = APIRouter(tags=["user"], responses=ERROR_RESPONSES)


@router.get("/me", operation_id="getMe")
async def get_me(principal: Annotated[Principal, Depends(get_principal)]) -> DataResponse[MeOut]:
    return controller.get_me(principal)
