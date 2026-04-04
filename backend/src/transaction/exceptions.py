"""Transaction domain HTTP exceptions."""

from fastapi import HTTPException, status


class TransactionNotFound(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found"
        )


class InvalidCSVFormat(HTTPException):
    def __init__(self, detail: str = "Invalid CSV format: missing required columns"):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class InvalidEncoding(HTTPException):
    def __init__(self, encoding: str = ""):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file encoding: {encoding}",
        )


class FileTooLarge(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds the maximum allowed (10 MB)",
        )


class UnsupportedFileType(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported file type. Please upload a CSV file.",
        )
