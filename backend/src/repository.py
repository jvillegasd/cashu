"""
Base repository class providing common database operations.

This module implements the repository pattern with a base class that provides
standard CRUD operations and advanced querying capabilities for SQLAlchemy models.

It also hosts the **auto-audit hook**: every ``create``/``update``/``delete``
that flows through this base class writes an ``AuditLog`` row automatically
when an :class:`~src.audit.context.AuditContext` has been stamped onto the
repository (the ``UnitOfWork`` does this when it is built from a request that
carries an authenticated user). Routers no longer need to call
``log_audit_event`` for vanilla CRUD; semantic events such as login, password
change, or budget copy still call it explicitly because their meaning cannot
be inferred from a row mutation alone.
"""

from inspect import signature
from typing import (
    TYPE_CHECKING,
    Any,
    Generic,
    List,
    Optional,
    Type,
    TypeVar,
    Union,
    cast,
)

from sqlalchemy import (
    ColumnElement,
    Delete,
    Join,
    Select,
    String,
    and_,
    asc,
    delete,
    desc,
    func,
    inspect,
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapper
from sqlalchemy.sql import FromClause
from sqlalchemy.sql.elements import OperatorExpression
from src.audit.constants import AuditAction
from src.audit.schemas import AuditEventIn
from src.audit.service import emit_audit_in_savepoint
from src.audit.snapshots import diff_snapshots, snapshot_columns
from src.exceptions import NotFound
from src.models import Base
from src.pagination import PaginationParams, PaginationResult
from src.schemas import QueryFilter

if TYPE_CHECKING:
    from src.audit.context import AuditContext

# Type variable for ORM models
T = TypeVar("T", bound=Base)
ModelReference = Union[FromClause, Type[Base]]


class BaseRepository(Generic[T]):
    """
    Base repository class providing common database operations.

    This class implements the repository pattern and provides a comprehensive
    set of methods for database operations including CRUD operations, pagination,
    filtering, and advanced querying capabilities.

    Type Parameters:
        T: The SQLAlchemy ORM model class this repository works with

    Attributes:
        model_class: The ORM model class this repository operates on

    Examples:
        # Create a repository for User model
        class UserRepository(BaseRepository[User]):
            def __init__(self):
                super().__init__(User)

        # Use the repository
        user_repo = UserRepository()

        # Basic CRUD operations
        user = await user_repo.create(name="John", email="john@example.com")
        user = await user_repo.get_by_id(1)
        user = await user_repo.update_by_id(1, name="Jane")
        deleted = await user_repo.delete_by_id(1)

        # Advanced operations
        users = await user_repo.find_all(
            filters=[QueryFilter(field_name="active", operation=eq, value=True)],
            pagination=PaginationParams(page=1, page_size=20)
        )

        # Search operations
        results = await user_repo.search(
            filters=[QueryFilter(field_name="name", operation=ilike, value="%john%")],
            pagination=PaginationParams(page=1, page_size=20)
        )
    """

    model_class: Type[T]

    #: When True, this repository never emits audit rows from its CRUD methods.
    #: Set on ``AuditLogRepository`` itself (to prevent recursive audit writes)
    #: and on high-volume / low-signal tables such as refresh tokens.
    __audit_skip__: bool = False

    def __init__(
        self,
        model_class: Type[T],
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        """
        Initialize the repository with a model class and session.

        Args:
            model_class: The SQLAlchemy ORM model class this repository operates on
            session: AsyncSession instance (required)
            audit_context: Optional request-scoped actor + client metadata.
                When provided, the auto-audit hook writes an audit row from
                every CRUD method. ``None`` (the default) silences the hook,
                which is the right behavior for background tasks, seeders,
                and tests that don't care about auditing.

        Raises:
            ValueError: If session is None
        """
        if session is None:
            raise ValueError(
                "Session is required. Repository must be used with a UnitOfWork."
            )

        self.model_class = model_class
        self._session = session
        self._audit_context = audit_context

    async def create(self, **kwargs) -> T:
        """
        Create a new model instance and save it to the database.

        Emits a generic ``CREATE`` audit row with a full snapshot of the
        persisted columns when an audit context is stamped on the repository.

        Args:
            **kwargs: Attributes to set on the model instance

        Returns:
            The created model instance with generated fields (ID, timestamps, etc.)

        Examples:
            # Create a new user
            user = await user_repo.create(name="John", email="john@example.com", active=True)
            print(f"Created user with ID: {user.id}")
        """
        instance = self.model_class(**kwargs)
        self._session.add(instance)
        await self._session.flush()
        await self._session.refresh(instance)

        await self._emit_audit(
            action=AuditAction.CREATE,
            instance=instance,
            after=snapshot_columns(instance),
        )
        return instance

    async def get_by_id(self, id: Any) -> T:
        """
        Get a model instance by its primary key ID. If the record is not found, it raises a `NotFound` exception.

        Args:
            id: Primary key value to search for

        Returns:
            Model instance if found, raises NotFound exception otherwise

        Examples:
            # Get user by ID
            user = await user_repo.get_by_id(1)
            if user:
                print(f"Found user: {user.name}")
        """
        result = await self._session.execute(
            select(self.model_class)
            .where(self.model_class.id == id)
            .where(self.model_class.deleted_at.is_(None))
        )
        record = result.scalar_one_or_none()
        if record is None:
            raise NotFound()
        return record

    async def update_by_id(self, id: Any, **kwargs) -> T:
        """
        Update a model instance by its primary key ID.

        Emits a generic ``UPDATE`` audit row with before/after column
        snapshots when an audit context is stamped. No-op updates (no
        column actually changed) are skipped to keep the log signal high.

        Args:
            id: Primary key value of the record to update
            **kwargs: Attributes to update on the model instance

        Returns:
            Updated model instance if found, raises NotFound exception otherwise

        Examples:
            # Update user by ID
            user = await user_repo.update_by_id(1, name="Jane", email="jane@example.com")
            if user:
                print(f"Updated user: {user.name}")
        """
        instance = await self.get_by_id(id)

        before = snapshot_columns(instance) if self._is_audit_enabled() else None

        for key, value in kwargs.items():
            setattr(instance, key, value)

        await self._session.flush()
        await self._session.refresh(instance)

        if before is not None:
            after = snapshot_columns(instance)
            if diff_snapshots(before, after):
                await self._emit_audit(
                    action=AuditAction.UPDATE,
                    instance=instance,
                    before=before,
                    after=after,
                )
        return instance

    async def delete_by_id(self, id: Any) -> bool:
        """
        Soft delete a model instance by its primary key ID.

        Emits a generic ``DELETE`` audit row with the pre-deletion column
        snapshot when an audit context is stamped.

        Args:
            id: Primary key value of the record to delete

        Returns:
            True if the record was found and soft deleted, False otherwise

        Examples:
            # Soft delete user by ID
            deleted = await user_repo.delete_by_id(1)
            if deleted:
                print("User soft deleted successfully")
        """
        instance = await self.get_by_id(id)
        before = snapshot_columns(instance) if self._is_audit_enabled() else None

        instance.soft_delete()
        await self._session.flush()

        await self._emit_audit(
            action=AuditAction.DELETE,
            instance=instance,
            before=before,
        )
        return True

    async def hard_delete_by_id(self, id: Any) -> bool:
        """
        Hard delete a model instance by its primary key ID (permanently removes from database).

        Emits a generic ``DELETE`` audit row with the pre-deletion column
        snapshot when an audit context is stamped. ``resource_id`` is captured
        before the row is removed.

        Args:
            id: Primary key value of the record to delete

        Returns:
            True if the record was found and hard deleted, False otherwise

        Examples:
            # Hard delete user by ID (permanent)
            deleted = await user_repo.hard_delete_by_id(1)
            if deleted:
                print("User permanently deleted")
        """
        instance = await self.get_by_id(id)
        before = snapshot_columns(instance) if self._is_audit_enabled() else None
        deleted_id = instance.id

        await self._session.delete(instance)
        await self._session.flush()

        await self._emit_audit(
            action=AuditAction.DELETE,
            instance=None,
            before=before,
            resource_id=deleted_id,
        )
        return True

    async def bulk_hard_delete(self, filters: List[QueryFilter]) -> int:
        """
        Hard-delete all records matching the given filters in a single query.

        Passes a DELETE statement to _build_index_query so the same filter
        logic as find_all is applied directly to the DELETE. When auditing
        is enabled, the rows are loaded with a preceding SELECT (using the
        same filters) so each audit row can carry a full ``before`` column
        snapshot — matching the per-row promise of ``hard_delete_by_id``.

        Args:
            filters: List of QueryFilter conditions to match records for deletion

        Returns:
            Number of deleted rows
        """
        if not self._is_audit_enabled():
            stmt = self._build_index_query(
                filters,
                query=delete(self.model_class),
                include_deleted=True,
            )
            result = await self._session.execute(stmt)
            await self._session.flush()
            return result.rowcount  # type: ignore[attr-defined, no-any-return]

        # Audit-enabled path: load the rows first so each emitted audit row
        # can carry a full ``before`` snapshot. Two queries instead of one,
        # but the trail is now actually useful for forensics. Domains that
        # need the fast single-statement path can mark the repo with
        # ``__audit_skip__`` (see ``AuthRefreshTokenRepository``).
        select_stmt = cast(
            Select[tuple[Any, ...]],
            self._build_index_query(filters, include_deleted=True),
        )
        select_result = await self._session.execute(select_stmt)
        instances = list(select_result.scalars().all())

        if not instances:
            return 0

        snapshots = [(inst.id, snapshot_columns(inst)) for inst in instances]

        delete_stmt = self._build_index_query(
            filters,
            query=delete(self.model_class),
            include_deleted=True,
        )
        delete_result = await self._session.execute(delete_stmt)
        await self._session.flush()

        for resource_id, before in snapshots:
            await self._emit_audit(
                action=AuditAction.DELETE,
                instance=None,
                resource_id=resource_id,
                before=before,
            )
        return delete_result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def bulk_create(self, values: List[dict[str, Any]]) -> List[T]:
        """
        Insert multiple records into the database in a single operation.

        Emits one ``CREATE`` audit row per inserted instance when an audit
        context is stamped on the repository.

        Args:
            values: List of dictionaries containing the data to insert

        Returns:
            List of model instances representing the inserted records

        Examples:
            # Bulk create users
            user_data = [
                {"name": "John", "email": "john@example.com"},
                {"name": "Jane", "email": "jane@example.com"},
                {"name": "Bob", "email": "bob@example.com"}
            ]
            users = await user_repo.bulk_create(user_data)
            print(f"Created {len(users)} users")
        """
        # Create model instances from the data
        instances = [self.model_class(**data) for data in values]

        # bulk_save_objects is not async, so we need to run it in a sync context
        await self._session.run_sync(
            lambda sync_session: sync_session.bulk_save_objects(instances)
        )
        await self._session.flush()

        # Refresh all instances to get generated fields
        for instance in instances:
            await self._session.refresh(instance)

        for instance in instances:
            await self._emit_audit(
                action=AuditAction.CREATE,
                instance=instance,
                after=snapshot_columns(instance),
            )

        return instances

    async def bulk_update(self, values: List[dict[str, Any]]):
        """
        Update multiple records in the database in a single operation.

        Emits one ``UPDATE`` audit row per row id in ``values`` when an audit
        context is stamped. Because ``bulk_update_mappings`` does not load
        instances, the audit row records only the changed column names — no
        before/after snapshot. Domains that need full diffs should call
        ``update_by_id`` per row instead.

        Args:
            values: List of dictionaries containing the data to update

        Examples:
            # Bulk update users
            user_data = [
                {"id": 1, "name": "John", "email": "john@example.com"},
                {"id": 2, "name": "Jane", "email": "jane@example.com"},
            ]
        """
        # bulk_update_mappings is not async, so we need to run it in a sync context
        mapper: Mapper[T] = inspect(self.model_class)
        await self._session.run_sync(
            lambda sync_session: sync_session.bulk_update_mappings(mapper, values)
        )
        await self._session.flush()

        if not self._is_audit_enabled():
            return

        for value in values:
            row_id = value.get("id")
            if row_id is None:
                continue
            changed = sorted(key for key in value.keys() if key != "id")
            # Explicit-details mode: ``bulk_update_mappings`` does not load
            # instances, so there is no before/after to snapshot. We pass the
            # column names directly under ``details["changed"]`` instead of
            # going through the snapshot/diff path (which would otherwise
            # store ``changed=["changed"]`` from diffing the wrapper dict).
            await self._emit_audit(
                action=AuditAction.UPDATE,
                instance=None,
                resource_id=row_id,
                details={"changed": changed},
            )

    async def find_one(
        self, filters: List[QueryFilter], include_deleted: bool = False
    ) -> Optional[T]:
        """
        Find a single model instance based on filters.

        Args:
            filters: List of QueryFilter objects defining the filtering criteria
            include_deleted: If True, include soft-deleted records in the search

        Returns:
            Model instance if found, None otherwise

        Examples:
            # Find user by email (excluding soft-deleted)
            user = await user_repo.find_one([
                QueryFilter(field_name="email", operation=eq, value="john@example.com")
            ])
            if user:
                print(f"Found user: {user.name}")

            # Find user by email (including soft-deleted)
            user = await user_repo.find_one([
                QueryFilter(field_name="email", operation=eq, value="john@example.com")
            ], include_deleted=True)
        """
        query = self._build_index_query(filters, include_deleted=include_deleted)
        result = await self._session.execute(query)
        return result.scalar_one_or_none()

    async def find_all(
        self,
        filters: Optional[List[QueryFilter]] = None,
        pagination: Optional[PaginationParams] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "desc",
        include_deleted: bool = False,
    ) -> PaginationResult[T]:
        """
        Find multiple model instances based on filters with pagination support.

        Args:
            filters: Optional list of QueryFilter objects defining the filtering criteria
            pagination: Optional pagination parameters
            sort_by: Optional field name to sort by
            sort_order: Sort direction ("asc" or "desc")
            include_deleted: If True, include soft-deleted records in the results

        Returns:
            PaginationResult containing model instances and pagination metadata

        Examples:
            # Find all active users with pagination (excluding soft-deleted)
            result = await user_repo.find_all(
                filters=[QueryFilter(field_name="active", operation=eq, value=True)],
                pagination=PaginationParams(page=1, page_size=20),
                sort_by="created_at",
                sort_order="desc"
            )
            print(f"Found {result.total} users")

            # Get all users including soft-deleted
            all_users = await user_repo.find_all(
                pagination=PaginationParams(page=-1),
                include_deleted=True
            )
        """
        if filters is None:
            filters = []

        if pagination is None:
            pagination = PaginationParams()

        query = cast(
            Select[tuple[Any, ...]],
            self._build_index_query(
                filters,
                sort_by=sort_by,
                sort_order=sort_order,
                include_deleted=include_deleted,
            ),
        )

        return await self._paginate_query(query, pagination)

    async def search(
        self,
        filters: List[QueryFilter],
        pagination: Optional[PaginationParams] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "desc",
        include_deleted: bool = False,
    ) -> PaginationResult[T]:
        """
        Search for model instances using OR logic between filters.

        This method is similar to find_all but uses OR logic instead of AND logic
        for combining filters, making it suitable for search operations.

        Args:
            filters: List of QueryFilter objects defining the search criteria
            pagination: Optional pagination parameters
            sort_by: Optional field name to sort by
            sort_order: Sort direction ("asc" or "desc")
            include_deleted: If True, include soft-deleted records in the search

        Returns:
            PaginationResult containing model instances and pagination metadata

        Examples:
            # Search for users by name or email (excluding soft-deleted)
            result = await user_repo.search([
                QueryFilter(field_name="name", operation=ilike, value="%john%"),
                QueryFilter(field_name="email", operation=ilike, value="%john%")
            ], pagination=PaginationParams(page=1, page_size=20))
            print(f"Found {result.total} matching users")

            # Search including soft-deleted records
            result = await user_repo.search([
                QueryFilter(field_name="name", operation=ilike, value="%john%"),
                QueryFilter(field_name="email", operation=ilike, value="%john%")
            ], pagination=PaginationParams(page=1, page_size=20), include_deleted=True)
        """
        if pagination is None:
            pagination = PaginationParams()

        query = cast(
            Select[tuple[Any, ...]],
            self._build_index_query(
                filters,
                sort_by=sort_by,
                sort_order=sort_order,
                is_search=True,
                include_deleted=include_deleted,
            ),
        )

        return await self._paginate_query(query, pagination)

    async def count(
        self, filters: Optional[List[QueryFilter]] = None, include_deleted: bool = False
    ) -> int:
        """
        Count the number of model instances matching the filters.

        Args:
            filters: Optional list of QueryFilter objects defining the filtering criteria
            include_deleted: If True, include soft-deleted records in the count

        Returns:
            Total count of matching records

        Examples:
            # Count active users (excluding soft-deleted)
            active_count = await user_repo.count([
                QueryFilter(field_name="active", operation=eq, value=True)
            ])
            print(f"There are {active_count} active_count} active users")

            # Count all users including soft-deleted
            total_count = await user_repo.count(include_deleted=True)
            print(f"There are {total_count} total users (including deleted)")
        """
        if filters is None:
            filters = []

        query = cast(
            Select[tuple[Any, ...]],
            self._build_index_query(filters, include_deleted=include_deleted),
        )
        count_query = select(func.count()).select_from(query.subquery())
        count_result = await self._session.execute(count_query)
        return count_result.scalar_one()

    async def exists(
        self, filters: List[QueryFilter], include_deleted: bool = False
    ) -> bool:
        """
        Check if any model instances exist matching the filters.

        Args:
            filters: List of QueryFilter objects defining the filtering criteria
            include_deleted: If True, include soft-deleted records in the check

        Returns:
            True if at least one matching record exists, False otherwise

        Examples:
            # Check if user with email exists (excluding soft-deleted)
            exists = await user_repo.exists([
                QueryFilter(field_name="email", operation=eq, value="john@example.com")
            ])
            if exists:
                print("User with this email already exists")

            # Check if user with email exists (including soft-deleted)
            exists = await user_repo.exists([
                QueryFilter(field_name="email", operation=eq, value="john@example.com")
            ], include_deleted=True)
        """
        result = await self.find_one(filters, include_deleted=include_deleted)
        return result is not None

    def build_query(
        self,
        filters: Optional[List[QueryFilter]] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "desc",
        is_search: bool = False,
        include_deleted: bool = False,
    ) -> Select[tuple[Any, ...]]:
        """
        Build a SQLAlchemy query without executing it.

        This method is useful when you need to customize the query before execution
        or when you want to use the query in more complex operations.

        Args:
            filters: Optional list of QueryFilter objects defining the filtering criteria
            sort_by: Optional field name to sort by
            sort_order: Sort direction ("asc" or "desc")
            is_search: If True, filters are combined with OR logic; if False, with AND logic
            include_deleted: If True, include soft-deleted records; if False, exclude them

        Returns:
            SQLAlchemy Select query

        Examples:
            # Build a custom query (excluding soft-deleted)
            query = user_repo.build_query(
                filters=[QueryFilter(field_name="active", operation=eq, value=True)],
                sort_by="created_at",
                sort_order="desc"
            )

            # Build a custom query (including soft-deleted)
            query = user_repo.build_query(
                filters=[QueryFilter(field_name="active", operation=eq, value=True)],
                sort_by="created_at",
                sort_order="desc",
                include_deleted=True
            )

            # Add custom joins or conditions
            query = query.join(Profile).where(Profile.verified == True)

            # Execute the query
            result = await user_repo.execute_query(query, PaginationParams(page=1, page_size=20))
        """
        if filters is None:
            filters = []

        return cast(
            Select[tuple[Any, ...]],
            self._build_index_query(
                filters,
                is_search=is_search,
                sort_by=sort_by,
                sort_order=sort_order,
                include_deleted=include_deleted,
            ),
        )

    async def execute_query(
        self,
        query: Select[tuple[Any, ...]],
        pagination: Optional[PaginationParams] = None,
    ) -> PaginationResult[T]:
        """
        Execute a custom SQLAlchemy query with pagination support.

        Args:
            query: SQLAlchemy Select query to execute
            pagination: Optional pagination parameters

        Returns:
            PaginationResult containing model instances and pagination metadata

        Examples:
            # Build and execute a custom query
            query = user_repo.build_query(
                filters=[QueryFilter(field_name="active", operation=eq, value=True)]
            )
            query = query.join(Profile).where(Profile.verified == True)

            result = await user_repo.execute_query(
                query,
                PaginationParams(page=1, page_size=20)
            )
        """
        if pagination is None:
            pagination = PaginationParams()

        return await self._paginate_query(query, pagination)

    def _build_index_query(
        self,
        filters: List[QueryFilter],
        query: Select[tuple[Any, ...]] | Delete | None = None,
        is_search: bool = False,
        sort_by: str | None = None,
        sort_order: str = "desc",
        include_deleted: bool = False,
    ) -> Select[tuple[Any, ...]] | Delete:
        """
        Build a complex query with filters, joins, and sorting.

        This function creates a flexible query builder that can handle:
        - Multiple filters with different operators
        - Automatic table joins for related data
        - Search queries (OR logic) vs filter queries (AND logic)
        - Sorting by fields in the main table or joined tables
        - Soft delete filtering (excludes deleted records by default)

        Args:
            filters: List of QueryFilter objects defining the filtering criteria
            query: Optional existing query to build upon (useful for complex queries)
            is_search: If True, filters are combined with OR logic; if False, with AND logic
            sort_by: Field name to sort by (can include table prefix like "table__field")
            sort_order: Sort direction ("asc" or "desc")
            include_deleted: If True, include soft-deleted records; if False, exclude them

        Returns:
            SQLAlchemy Select query with all filters, joins, and sorting applied
        """
        is_delete = isinstance(query, Delete)
        joins: dict[str, ModelReference] = {}
        crafted_filters: list[OperatorExpression[Any]] = []

        if query is not None and not is_delete:
            joins = self._get_joined_models(cast(Select[tuple[Any, ...]], query))
        elif query is None:
            query = select(self.model_class)

        # Add soft delete filter (exclude deleted records by default)
        if not include_deleted and hasattr(self.model_class, "deleted_at"):
            crafted_filters.append(self.model_class.deleted_at.is_(None))

        for raw_filter in filters:
            column: ColumnElement[Any] | None = None

            if raw_filter.relation_table_name:
                if is_delete:
                    continue  # DELETE doesn't support joins
                # Handle related table filters using generic approach
                relation_model_class = self._find_related_model(
                    raw_filter.relation_table_name
                )
                if relation_model_class is None:
                    continue

                relation_column = getattr(
                    relation_model_class, raw_filter.field_name, None
                )
                if relation_column is None:
                    continue

                if raw_filter.relation_table_name not in joins:
                    join_condition = self._construct_join_condition(
                        relation_model_class
                    )
                    if join_condition is None:
                        continue

                    joins[raw_filter.relation_table_name] = relation_model_class
                    query = cast(Select[tuple[Any, ...]], query).join(
                        relation_model_class, join_condition
                    )

                column = relation_column
            else:
                column = getattr(self.model_class, raw_filter.field_name, None)

            if column is None:
                continue

            if self._raw_value_needs_to_be_parsed_to_str(raw_filter, column):
                raw_filter.value = str(raw_filter.value)

            if (new_filter := self._create_filter(raw_filter, column)) is not None:
                crafted_filters.append(new_filter)

        if not is_delete:
            query = self._apply_sorting(
                cast(Select[tuple[Any, ...]], query), joins, sort_by, sort_order
            )

        return (
            query.where(or_(*crafted_filters))
            if is_search
            else query.where(and_(*crafted_filters))
        )

    def _apply_sorting(
        self,
        query: Select[tuple[Any, ...]],
        models: dict[str, ModelReference],
        sort_by: str | None = None,
        sort_order: str = "desc",
    ) -> Select[tuple[Any, ...]]:
        """
        Apply sorting to a query, supporting both main model and joined model fields.

        This function handles sorting by fields in the main model or any joined models.
        If no sort field is specified or the field doesn't exist, it defaults to
        sorting by the main table's ID field in descending order.

        Args:
            query: SQLAlchemy query to apply sorting to
            models: Dictionary mapping table names to their model classes (for joins)
            sort_by: Field name to sort by. Can include table prefix like "table__field".
                     If None or invalid, defaults to main_model.id desc
            sort_order: Sort direction ("asc" or "desc")

        Returns:
            Query with sorting applied
        """
        if not sort_by or not hasattr(self.model_class, sort_by):
            return query.order_by(self.model_class.id.desc())

        order_func = asc if sort_order.lower() == "asc" else desc

        if "__" in sort_by:
            table_name, field_name = sort_by.split("__", 1)
            table_model = models.get(table_name)
            if table_model is not None and hasattr(table_model, field_name):
                return query.order_by(order_func(getattr(table_model, field_name)))

        return query.order_by(order_func(getattr(self.model_class, sort_by)))

    def _raw_value_needs_to_be_parsed_to_str(
        self, raw_filter: QueryFilter, column: ColumnElement[Any]
    ) -> bool:
        """
        Determine if a filter value needs to be converted to string.

        This function checks if a numeric value needs to be converted to string
        when comparing against a string column. This is useful for handling
        cases where numeric IDs or codes are stored as strings in the database.

        Args:
            raw_filter: The filter containing the value to check
            column: The database column being compared against

        Returns:
            True if the value should be converted to string, False otherwise
        """
        raw_value_is_numeric: bool = isinstance(raw_filter.value, int) or isinstance(
            raw_filter.value, float
        )
        column_type_is_string: bool = isinstance(column.type, String)
        return raw_value_is_numeric and column_type_is_string

    def _create_filter(
        self, raw_filter: QueryFilter, column: ColumnElement[Any]
    ) -> OperatorExpression[Any]:
        """
        Create a SQLAlchemy filter condition from a QueryFilter.

        This function dynamically creates filter conditions based on the operation
        and value provided in the QueryFilter. It supports both unary operations
        (like is_null, is_not_null) and binary operations (like eq, gt, like).

        Args:
            raw_filter: QueryFilter containing the operation and value
            column: SQLAlchemy column to apply the filter to

        Returns:
            SQLAlchemy filter condition, or None if the operation cannot be applied
        """
        op_args_numbers: int = len(signature(raw_filter.operation).parameters)
        if op_args_numbers == 2 and raw_filter.value is not None:
            return raw_filter.operation(column, raw_filter.value)  # type: ignore[no-any-return]

        return raw_filter.operation(column)  # type: ignore[no-any-return]

    def _construct_join_condition(
        self, relation_model: type[Base]
    ) -> ColumnElement[bool] | None:
        """
        Automatically construct a join condition between two ORM models.

        This function analyzes the foreign key relationships between two models
        and constructs the appropriate join condition. It checks both directions:
        - Foreign keys in the main model pointing to the relation model
        - Foreign keys in the relation model pointing to the main model

        Args:
            relation_model: The ORM model class to join to

        Returns:
            SQLAlchemy join condition, or None if no relationship is found
        """
        # Get the table objects from the models
        main_table = self.model_class.__table__
        relation_table = relation_model.__table__

        for fk in main_table.foreign_keys:
            if fk.column.table == relation_table:
                return getattr(self.model_class, fk.parent.name) == getattr(  # type: ignore[no-any-return]
                    relation_model, fk.column.name
                )

        for fk in relation_table.foreign_keys:
            if fk.column.table == main_table:
                return getattr(relation_model, fk.parent.name) == getattr(  # type: ignore[no-any-return]
                    self.model_class, fk.column.name
                )

        return None

    def _find_related_model(self, table_name: str) -> type[Base] | None:
        """
        Find a related model class by table name using SQLAlchemy's metadata.

        This function searches through all models registered in the Base metadata
        to find a model with the specified table name. This makes the function
        generic and reusable across different projects.

        Args:
            table_name: The name of the related table to find

        Returns:
            The related ORM model class, or None if not found
        """
        # Get the metadata from the model's base class
        metadata = self.model_class.metadata
        registry = self.model_class.registry

        # Search through all tables in the metadata
        relation_table = metadata.tables.get(table_name)
        if relation_table is None:
            return None

        for mapper in registry.mappers:
            if mapper.local_table == relation_table:
                return mapper.class_

        return None

    def _get_joined_models(
        self, query: Select[tuple[Any, ...]]
    ) -> dict[str, ModelReference]:
        """
        Extract information about models that are already joined in a query.

        This function inspects a SQLAlchemy Select query to identify all models
        that have been joined. It's useful for avoiding duplicate joins when
        building complex queries incrementally.

        Args:
            query: SQLAlchemy Select query to inspect

        Returns:
            Dictionary mapping model names to their model classes (FromClause or model class)
        """
        joined_tables: dict[str, ModelReference] = {}

        for clause in query._from_obj:
            if isinstance(clause, Join):
                # In SQLAlchemy joins, .right is always the new table being added
                # .left is either the main table or a previous join result
                if hasattr(clause.right, "__tablename__"):
                    # This is an ORM model class
                    joined_tables[clause.right.__tablename__] = clause.right
                elif isinstance(clause.right, Select):
                    # For subqueries, you might need to recursively inspect the subquery
                    joined_tables.update(self._get_joined_models(clause.right))

        return joined_tables

    async def _paginate_query(
        self, query: Select[tuple[Any, ...]], pagination_params: PaginationParams
    ) -> PaginationResult[T]:
        """
        Execute a paginated query and return results with metadata.

        This internal method handles the core pagination logic:
        1. Counts total records (excluding pagination)
        2. Applies offset and limit based on pagination parameters
        3. Executes the query and returns model instances
        4. Returns a PaginationResult with items and metadata

        Args:
            query: Main query to paginate
            pagination_params: Pagination parameters (page, page_size, etc.)

        Returns:
            PaginationResult containing model instances and pagination metadata
        """
        # Count total records
        count_query = select(func.count()).select_from(query.subquery())
        count_result = await self._session.execute(count_query)
        total = count_result.scalar_one()

        # Apply pagination
        offset = (pagination_params.page - 1) * pagination_params.page_size
        paginated_query = (
            query.offset(offset).limit(pagination_params.page_size)
            if not pagination_params.get_all
            else query
        )

        # Execute query
        result = await self._session.execute(paginated_query)

        # Handle different result types based on query structure
        if len(query.column_descriptions) == 1:
            # Single model query - return model instances
            items = list(result.scalars().all())
        else:
            # Multi-model query (joins) - return tuples of model instances or columns
            items = list(result.all())

        return PaginationResult(
            items=items,
            total=total,
            page=pagination_params.page,
            page_size=pagination_params.page_size,
        )

    def _is_audit_enabled(self) -> bool:
        """Whether the auto-audit hook should fire on the next CRUD call.

        Auditing is off when no context has been stamped (e.g. background
        task, raw test instantiation) or when the repository class opts out
        via ``__audit_skip__``. The latter is how we prevent the audit log
        repository from auditing its own writes and how we keep noisy
        token-rotation tables out of the trail.
        """

        if self._audit_context is None:
            return False
        if getattr(type(self), "__audit_skip__", False):
            return False
        return True

    async def _emit_audit(
        self,
        *,
        action: str,
        instance: T | None,
        before: dict[str, Any] | None = None,
        after: dict[str, Any] | None = None,
        resource_id: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Build and persist an audit row for a repository-level mutation.

        Two mutually exclusive ways to build the ``details`` payload:

        - **Snapshot mode** (the common case): pass ``before`` and/or ``after``
          column dicts. The helper stores them under ``details["before"]`` /
          ``details["after"]`` and computes ``details["changed"]`` from the
          diff. This is what ``create / update_by_id / delete_by_id /
          hard_delete_by_id / bulk_create`` use.
        - **Explicit mode**: pass a fully-formed ``details`` dict. The helper
          stores it as-is and skips snapshot diffing entirely. Used by
          ``bulk_update``, where the rows aren't loaded so there's no
          before/after to diff — only the names of columns being written.

        Mixing the two would produce a wrong ``changed`` field (the bug fixed
        in this commit), so callers must pick one mode.

        The repository never raises out of this helper: a missing context, a
        skipped model, or a SAVEPOINT failure all collapse to "no audit row
        written" so the caller's mutation is never poisoned by an audit
        problem. The actual SAVEPOINT lives in
        :func:`src.audit.service.emit_audit_in_savepoint`.
        """

        if not self._is_audit_enabled():
            return

        # ``_audit_context`` is guaranteed non-None here by ``_is_audit_enabled``;
        # ``cast`` narrows the type without a runtime ``assert`` (bandit B101
        # flags asserts in production because ``python -O`` strips them).
        context = cast("AuditContext", self._audit_context)

        effective_resource_id: int | None = resource_id
        if effective_resource_id is None and instance is not None:
            effective_resource_id = getattr(instance, "id", None)

        if details is None:
            details = {}
            if before is not None:
                details["before"] = before
            if after is not None:
                details["after"] = after
            if before is not None or after is not None:
                details["changed"] = diff_snapshots(before, after)

        event = AuditEventIn(
            action=action,
            resource_type=self.model_class.__tablename__,
            user_id=context.user_id,
            tenant_id=context.tenant_id,
            resource_id=effective_resource_id,
            ip_address=context.ip_address,
            user_agent=context.user_agent,
            details=details or None,
        )
        await emit_audit_in_savepoint(self._session, event)
