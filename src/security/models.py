from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.models import Base

if TYPE_CHECKING:
    from src.auth.models import AuthUser


class SecurityRole(Base):
    """Security role model representing user roles."""

    __tablename__ = "security_role"

    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    detailed_name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Relationships
    users: Mapped[List["AuthUser"]] = relationship("AuthUser", back_populates="role")
    permissions: Mapped[List["SecurityRolePermission"]] = relationship(
        "SecurityRolePermission", back_populates="role"
    )

    def __repr__(self) -> str:
        return f"SecurityRole(id={self.id!r}, name={self.name!r})"


class SecurityPermission(Base):
    """Security permission model representing endpoint permissions."""

    __tablename__ = "security_permission"

    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    description: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    # Relationships
    role_permissions: Mapped[List["SecurityRolePermission"]] = relationship(
        "SecurityRolePermission", back_populates="permission"
    )

    def __repr__(self) -> str:
        return f"SecurityPermission(id={self.id!r}, name={self.name!r})"


class SecurityRolePermission(Base):
    """Security role permission model representing role-permission assignments."""

    __tablename__ = "security_role_permission"

    role_id: Mapped[int] = mapped_column(
        ForeignKey("security_role.id", ondelete="CASCADE"), nullable=False
    )
    permission_id: Mapped[int] = mapped_column(
        ForeignKey("security_permission.id", ondelete="CASCADE"), nullable=False
    )

    # Relationships
    role: Mapped["SecurityRole"] = relationship(
        "SecurityRole", back_populates="permissions"
    )
    permission: Mapped["SecurityPermission"] = relationship(
        "SecurityPermission", back_populates="role_permissions"
    )

    def __repr__(self) -> str:
        return f"SecurityRolePermission(id={self.id!r}, role_id={self.role_id!r}, permission_id={self.permission_id!r})"
