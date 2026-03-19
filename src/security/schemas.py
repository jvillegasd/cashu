from typing import Optional

from pydantic import ConfigDict, Field
from src.schemas import Schema


class RoleBase(Schema):
    """Base schema for security role fields"""

    name: str = Field(description="Role name")
    detailed_name: str = Field(description="Role detailed name")
    description: Optional[str] = Field(default=None, description="Role description")


class PermissionBase(Schema):
    """Base schema for security permission fields"""

    name: str = Field(description="Permission name")
    description: Optional[str] = Field(
        default=None, description="Permission description"
    )


class RoleBasicInfo(Schema):
    """Basic role information for user context"""

    model_config = ConfigDict(**Schema.model_config, from_attributes=True)

    id: int = Field(description="Role ID")
    name: str = Field(description="Role name")
    detailed_name: str = Field(description="Role detailed name")


class RoleCreateIn(RoleBase):
    """Schema for role creation input"""

    pass


class RoleUpdateIn(Schema):
    """Schema for role update input"""

    name: Optional[str] = Field(default=None, description="Role name")
    detailed_name: Optional[str] = Field(default=None, description="Role detailed name")
    description: Optional[str] = Field(default=None, description="Role description")


class PermissionCreateIn(PermissionBase):
    """Schema for permission creation input"""

    pass


class PermissionUpdateIn(Schema):
    """Schema for permission update input"""

    name: Optional[str] = Field(default=None, description="Permission name")
    description: Optional[str] = Field(
        default=None, description="Permission description"
    )


class RoleOut(RoleBase):
    """Schema for role output"""

    model_config = ConfigDict(**RoleBase.model_config, from_attributes=True)
    id: int = Field(description="Role ID")


class PermissionOut(PermissionBase):
    """Schema for permission output"""

    model_config = ConfigDict(**PermissionBase.model_config, from_attributes=True)
    id: int = Field(description="Permission ID")
