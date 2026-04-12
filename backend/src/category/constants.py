"""Category domain constants."""

from enum import Enum

READ_CATEGORY_PERMISSION = "read_category"
CREATE_CATEGORY_PERMISSION = "create_category"
UPDATE_CATEGORY_PERMISSION = "update_category"
DELETE_CATEGORY_PERMISSION = "delete_category"


class RolloverType(str, Enum):
    NONE = "none"
    SAME_CATEGORY = "same_category"
    GENERAL_POOL = "general_pool"
