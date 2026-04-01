from math import ceil
from typing import Any, ClassVar, Generic, List, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, computed_field

T = TypeVar("T")


class PaginationParams(BaseModel):
    """
    Pagination parameters for API requests.

    This model defines the standard pagination parameters that can be used
    in API endpoints to control data retrieval and sorting.

    Attributes:
        page: Page number (1-based indexing). Use -1 to retrieve all items without pagination.
        page_size: Number of items per page (1-100). Ignored when page=-1.
        sort_by: Field name to sort by. If None, uses default sorting.
        sort_order: Sort direction - 'asc' for ascending, 'desc' for descending.

    Examples:
        # Standard pagination
        params = PaginationParams(page=1, page_size=20, sort_by="created_at", sort_order="desc")

        # Get all items
        params = PaginationParams(page=-1)

        # Default values
        params = PaginationParams()  # page=1, page_size=20, sort_order="desc"
    """

    page: int = Field(
        default=1, ge=-1, description="Page number (1-based). Use -1 to get all items."
    )
    page_size: int = Field(
        default=20, ge=1, le=100, description="Number of items per page"
    )
    sort_by: Optional[str] = Field(default=None, description="Field to sort by")
    sort_order: str = Field(
        default="desc", pattern="^(asc|desc)$", description="Sort order (asc or desc)"
    )

    @property
    def get_all(self) -> bool:
        """
        Check if this request should return all items (page == -1).

        Returns:
            True if page is -1 (get all items), False otherwise.
        """
        return self.page == -1


class PaginationResponse(BaseModel, Generic[T]):
    """
    Pydantic model for pagination responses.

    This model provides a standardized structure for paginated API responses.
    It supports arbitrary types to handle ORM model instances, Pydantic schemas, and other complex objects.

    Type Parameters:
        T: The type of items in the response (e.g., User, Product, etc.)

    Attributes:
        items: List of items for the current page
        total: Total number of items across all pages
        page: Current page number (1-based)
        page_size: Number of items per page
        total_pages: Total number of pages (computed)
        has_next: Whether there is a next page available (computed)
        has_prev: Whether there is a previous page available (computed)

    Examples:
        # Create from PaginationResult with SQLAlchemy models
        result = PaginationResult[User](items=users, total=100, page=1, page_size=20)
        response = PaginationResponse.from_pagination_result(result, result.items)

        # Create from PaginationResult with Pydantic schemas
        result = PaginationResult[Item](items=items, total=100, page=1, page_size=20)
        item_schemas = [ItemOut.model_validate(item) for item in result.items]
        response = PaginationResponse.from_pagination_result(result, item_schemas)

        # Direct creation
        response = PaginationResponse[User](
            items=users,
            total=100,
            page=1,
            page_size=20
        )
        # total_pages, has_next, has_prev are computed automatically
    """

    model_config: ClassVar[ConfigDict] = ConfigDict(arbitrary_types_allowed=True)

    items: List[T]
    total: int = Field(description="Total number of items")
    page: int = Field(description="Current page number")
    page_size: int = Field(description="Number of items per page")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total_pages(self) -> int:
        """
        Compute the total number of pages.

        Returns:
            Total number of pages based on total items and page size
        """
        if self.page == -1:  # get_all case
            return 1
        return ceil(self.total / self.page_size) if self.total > 0 else 0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def has_next(self) -> bool:
        """
        Check if there is a next page available.

        Returns:
            True if there is a next page, False otherwise
        """
        if self.page == -1:  # get_all case
            return False
        return self.page < self.total_pages

    @computed_field  # type: ignore[prop-decorator]
    @property
    def has_prev(self) -> bool:
        """
        Check if there is a previous page available.

        Returns:
            True if there is a previous page, False otherwise
        """
        if self.page == -1:  # get_all case
            return False
        return self.page > 1

    @classmethod
    def from_pagination_result(
        cls, pagination_result: "PaginationResult[T]", results: List[Any]
    ) -> "PaginationResponse[T]":
        """
        Create a PaginationResponse from a PaginationResult instance and results.

        This class method converts a PaginationResult object to a PaginationResponse
        Pydantic model, making it suitable for API responses. It allows you to
        pass custom results that may differ from the original items in the
        PaginationResult.

        Args:
            pagination_result: PaginationResult instance containing pagination metadata
            results: List of items to include in the response (can be different from pagination_result.items)

        Returns:
            PaginationResponse[Any]: A Pydantic model ready for API response

        Examples:
            # Convert from database result with original items
            db_result = PaginationResult[User](items=users, total=100, page=1, page_size=20)
            api_response = PaginationResponse.from_pagination_result(db_result, db_result.items)
            return api_response

            # Convert with transformed results (SQLAlchemy models)
            db_result = PaginationResult[User](items=users, total=100, page=1, page_size=20)
            user_dtos = [UserDTO.from_orm(user) for user in db_result.items]
            api_response = PaginationResponse.from_pagination_result(db_result, user_dtos)

            # Convert with Pydantic schemas
            db_result = PaginationResult[Item](items=items, total=100, page=1, page_size=20)
            item_schemas = [ItemOut.model_validate(item) for item in db_result.items]
            api_response = PaginationResponse.from_pagination_result(db_result, item_schemas)

            # In FastAPI endpoint
            @app.post("/items/search")
            async def search_items(params: PaginationParams):
                result = await search_items_service(params)
                item_schemas = [ItemOut.model_validate(item) for item in result.items]
                return PaginationResponse.from_pagination_result(result, item_schemas)
        """
        return cls(
            items=results,
            total=pagination_result.total,
            page=pagination_result.page,
            page_size=pagination_result.page_size,
        )


class PaginationResult(Generic[T]):
    """
    Internal result object containing paginated data and metadata.

    This class serves as an intermediate representation of paginated data
    before converting to a Pydantic response model. It's useful when working
    with raw database results that need to be converted to typed models.

    Attributes:
        items: List of raw item dictionaries from database queries
        total: Total number of items across all pages
        page: Current page number (1-based, or -1 for all items)
        page_size: Number of items per page

    Examples:
        # Create from database query results
        result = PaginationResult(
            items=raw_user_data,  # List of User instances from database
            total=total_count,
            page=1,
            page_size=20
        )
    """

    def __init__(
        self,
        items: List[T],
        total: int,
        page: int,
        page_size: int,
    ):
        """
        Initialize a PaginationResult instance.

        Args:
            items: List of raw item dictionaries (typically from database queries)
            total: Total number of items across all pages
            page: Current page number (1-based, or -1 for all items)
            page_size: Number of items per page (ignored when page=-1)
        """
        self.items = items
        self.total = total
        self.page = page
        self.page_size = page_size

    def to_dict(self) -> dict[str, Any]:
        return {
            "items": self.items,
            "total": self.total,
            "page": self.page,
            "page_size": self.page_size,
        }
