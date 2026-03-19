from typing import Any

from fastapi import HTTPException, status


class DetailedHTTPException(HTTPException):
    STATUS_CODE = status.HTTP_500_INTERNAL_SERVER_ERROR
    DETAIL = "Error en el servidor."

    def __init__(
        self,
        detail: str | None = None,
        status_code: int | None = None,
        **kwargs: dict[str, Any],
    ) -> None:
        super().__init__(
            status_code=status_code or self.STATUS_CODE,
            detail=detail or self.DETAIL,
            **kwargs,
        )


class PermissionDenied(DetailedHTTPException):
    STATUS_CODE = status.HTTP_403_FORBIDDEN
    DETAIL = "Permiso denegado."


class NotFound(DetailedHTTPException):
    STATUS_CODE = status.HTTP_404_NOT_FOUND
    DETAIL = "No se encontró el recurso."


class BadRequest(DetailedHTTPException):
    STATUS_CODE = status.HTTP_400_BAD_REQUEST
    DETAIL = "Solicitud incorrecta."


class Conflict(DetailedHTTPException):
    STATUS_CODE = status.HTTP_409_CONFLICT
    DETAIL = "Conflicto con el estado actual del recurso."


class UnsupportedMediaFile(DetailedHTTPException):
    STATUS_CODE = status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
    DETAIL = "Archivo no soportado"


class NotAuthenticated(DetailedHTTPException):
    STATUS_CODE = status.HTTP_401_UNAUTHORIZED
    DETAIL = "Usuario no autenticado."

    def __init__(self) -> None:
        super().__init__(headers={"WWW-Authenticate": "Bearer"})


class InvalidComplexQueryOperator(BadRequest):
    DETAIL = "El operador elegido para el filtro es invalido."


class InvalidFilterField(BadRequest):
    DETAIL = "El campo elegido para el filtro no está permitido."


class InvalidFilterOperator(BadRequest):
    DETAIL = "El operador elegido para el filtro no está permitido para este campo."
