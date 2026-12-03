from api.modules.user.schemas import MeOut
from api.schemas import DataResponse
from core.modules.auth import Principal


def get_me(principal: Principal) -> DataResponse[MeOut]:
    return DataResponse(data=MeOut.from_domain(principal))
