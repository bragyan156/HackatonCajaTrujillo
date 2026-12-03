from core.modules.auth.application.ports import TokenVerifierPort
from core.modules.auth.domain.entities import Principal
from core.modules.user.application.services.user_service import UserService


class AuthService:
    def __init__(self, verifier: TokenVerifierPort, users: UserService) -> None:
        self._verifier = verifier
        self._users = users

    async def authenticate(self, token: str) -> Principal:
        claims = await self._verifier.verify(token)
        role = await self._users.get_role(claims.user_id)
        return Principal(user_id=claims.user_id, email=claims.email, role=role)
