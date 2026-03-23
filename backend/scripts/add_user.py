"""
Script to add a user to the database.

Creates a new tenant and owner user, or adds a user to an existing tenant.

Usage:
    # Create a new user with a new tenant
    uv run python -m scripts.add_user \
        --fullname "John Doe" \
        --email "john@example.com" \
        --password "MyStr0ng!Pass" \
        --tenant-name "John's Budget"

    # Add a user to an existing tenant
    uv run python -m scripts.add_user \
        --fullname "Jane Doe" \
        --email "jane@example.com" \
        --password "MyStr0ng!Pass" \
        --tenant-id 1
"""

import argparse
import asyncio
import sys
from datetime import datetime, timezone

from src.auth.constants import DEFAULT_USER_ROLE, TENANT_OWNER_ROLE
from src.auth.schemas import UserOut
from src.auth.service import _create_user_internal, create_tenant_with_owner
from src.tenant.schemas import TenantCreateIn, TenantWithUserCreateIn
from src.unit_of_work import UnitOfWork


async def add_user_to_existing_tenant(
    fullname: str,
    email: str,
    password: str,
    tenant_id: int,
    role: str,
) -> UserOut:
    async with UnitOfWork() as uow:
        user = await _create_user_internal(
            fullname=fullname,
            email=email,
            password=password,
            role_name=role,
            tenant_id=tenant_id,
            uow=uow,
        )
        # CLI-created users are pre-verified
        await uow.auth_users.update_by_id(
            user.id, email_verified_at=datetime.now(timezone.utc)
        )
        return user


async def add_user_with_new_tenant(
    fullname: str,
    email: str,
    password: str,
    tenant_name: str,
) -> None:
    async with UnitOfWork() as uow:
        result = await create_tenant_with_owner(
            TenantWithUserCreateIn(
                tenant=TenantCreateIn(name=tenant_name),
                user_fullname=fullname,
                user_email=email,
                user_password=password,
            ),
            uow,
        )
        # CLI-created users are pre-verified
        await uow.auth_users.update_by_id(
            result.user_id, email_verified_at=datetime.now(timezone.utc)
        )
        print(  # noqa: T201 — CLI script output
            f"Created tenant '{tenant_name}' (id={result.tenant.id}) "
            f"with owner '{email}' (id={result.user_id})"
        )


async def main(args: argparse.Namespace) -> None:
    if args.tenant_id:
        user = await add_user_to_existing_tenant(
            fullname=args.fullname,
            email=args.email,
            password=args.password,
            tenant_id=args.tenant_id,
            role=args.role,
        )
        print(  # noqa: T201
            f"Created user '{user.email}' (id={user.id}) "
            f"in tenant {args.tenant_id} with role '{args.role}'"
        )
    elif args.tenant_name:
        await add_user_with_new_tenant(
            fullname=args.fullname,
            email=args.email,
            password=args.password,
            tenant_name=args.tenant_name,
        )
    else:
        print("Error: provide either --tenant-id or --tenant-name")  # noqa: T201
        sys.exit(1)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Add a user to the database.")
    parser.add_argument("--fullname", required=True, help="User's full name")
    parser.add_argument("--email", required=True, help="User's email address")
    parser.add_argument(
        "--password",
        required=True,
        help="User's password (must meet strength requirements)",
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--tenant-id", type=int, help="Add user to an existing tenant")
    group.add_argument("--tenant-name", help="Create a new tenant with this name")

    parser.add_argument(
        "--role",
        default=DEFAULT_USER_ROLE,
        choices=[DEFAULT_USER_ROLE, TENANT_OWNER_ROLE],
        help=f"Role to assign (default: {DEFAULT_USER_ROLE})",
    )

    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(main(parse_args()))
