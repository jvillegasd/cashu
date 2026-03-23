"""Account domain HTTP exceptions."""

from fastapi import HTTPException, status


class AccountNotFound(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND, detail="Account not found"
        )
