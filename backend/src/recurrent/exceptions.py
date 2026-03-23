"""Recurrent transaction domain HTTP exceptions."""

from fastapi import HTTPException, status


class RecurrentTransactionNotFound(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recurrent transaction not found",
        )
