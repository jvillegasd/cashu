from fastapi import Depends, Request
from src.auth import service as auth_service
from src.auth.jwt_utils import parse_jwt_user_data
from src.auth.schemas import JWTData
from src.dependencies import UnitOfWorkDependency
from src.security.constants import ErrorCode
from src.security.exceptions import AuthorizationFailed


class RBACAuthorizer:
    def __init__(self, permission_name: str):
        self.permission_name: str = permission_name

    async def __call__(
        self,
        request: Request,
        uow: UnitOfWorkDependency,
        current_user: JWTData = Depends(parse_jwt_user_data),
    ):
        user = await auth_service.get_user_by_id(current_user.user_id, uow)
        if not user:
            raise AuthorizationFailed()

        if not user.role:
            raise AuthorizationFailed(ErrorCode.SECURITY_ROLE_NOT_FOUND)

        role_permission = (
            await uow.security_role_permissions.get_by_role_and_permission_name(
                role_id=user.role.id, permission_name=self.permission_name
            )
        )

        if not role_permission:
            raise AuthorizationFailed(
                f"El usuario con el rol_id {user.role.id} no tiene el permiso '{self.permission_name}'"
            )

        return True
