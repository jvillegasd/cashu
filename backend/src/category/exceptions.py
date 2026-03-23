"""Category domain HTTP exceptions."""

from fastapi import HTTPException, status


class CategoryNotFound(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )


class CategoryGroupNotFound(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category group not found"
        )
