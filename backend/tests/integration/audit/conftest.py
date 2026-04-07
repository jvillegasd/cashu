"""Audit integration tests reuse the multi-role RBAC fixtures.

Importing from ``tests.integration.security.conftest`` makes ``admin_client``,
``owner_client``, ``regular_user_client``, ``rbac_test_data``, ``account_id``,
and ``category_id`` available to every test module in this package.
"""

from tests.integration.security.conftest import (  # noqa: F401
    ADMIN_ONLY_PERMISSIONS,
    ALL_BUSINESS_PERMISSIONS,
    USER_ROLE_PERMISSIONS,
    account_id,
    admin_client,
    category_id,
    owner_client,
    rbac_test_data,
    regular_user_client,
)
