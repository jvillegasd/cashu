"""Transaction domain constants."""

MAX_CSV_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_CSV_CONTENT_TYPES = {"text/csv", "application/vnd.ms-excel", "text/plain"}

READ_TRANSACTION_PERMISSION = "read_transaction"
CREATE_TRANSACTION_PERMISSION = "create_transaction"
UPDATE_TRANSACTION_PERMISSION = "update_transaction"
DELETE_TRANSACTION_PERMISSION = "delete_transaction"
EXPORT_TRANSACTION_PERMISSION = "export_transaction"
IMPORT_TRANSACTION_PERMISSION = "import_transaction"
