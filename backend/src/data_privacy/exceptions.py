"""Data privacy domain HTTP exceptions."""

from src.exceptions import BadRequest


class ErasurePasswordMismatch(BadRequest):
    DETAIL = "Contraseña incorrecta. La eliminación de datos requiere confirmación."
