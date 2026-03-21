from typing import Optional

from src.interfaces import IUnitOfWork
from src.security.schemas import RoleOut


async def get_role_by_id(role_id: int, uow: IUnitOfWork) -> RoleOut:
    role = await uow.security_roles.get_by_id(role_id)

    return RoleOut.model_validate(role)


async def get_role_by_name(role_name: str, uow: IUnitOfWork) -> Optional[RoleOut]:
    role = await uow.security_roles.get_by_name(role_name)
    if role:
        return RoleOut.model_validate(role)
    return None
