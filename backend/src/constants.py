import os
from collections.abc import Callable
from enum import Enum
from typing import Any

from sqlalchemy import func

_current_dir: str = os.path.dirname(os.path.abspath(__file__))
ROOT_PATH = os.path.abspath(os.path.join(_current_dir, ".."))

DB_NAMING_CONVENTION = {
    "ix": "%(column_0_label)s_idx",
    "uq": "%(table_name)s_%(column_0_name)s_key",
    "ck": "%(table_name)s_%(constraint_name)s_check",
    "fk": "%(table_name)s_%(column_0_name)s_%(referred_table_name)s_fkey",
    "pk": "%(table_name)s_pkey",
}

BRACKET_OPERATORS: dict[str, Callable[..., Any]] = {
    "[is_null]": lambda f: f.is_(None),
    "[is_not_null]": lambda f: f.isnot(None),
    "[==]": lambda f, a: f == a,
    "[eq]": lambda f, a: f == a,
    "[!=]": lambda f, a: f != a,
    "[ne]": lambda f, a: f != a,
    "[>]": lambda f, a: f > a,
    "[gt]": lambda f, a: f > a,
    "[<]": lambda f, a: f < a,
    "[lt]": lambda f, a: f < a,
    "[>=]": lambda f, a: f >= a,
    "[ge]": lambda f, a: f >= a,
    "[<=]": lambda f, a: f <= a,
    "[le]": lambda f, a: f <= a,
    "[like]": lambda f, a: f.like(a),
    "[ilike]": lambda f, a: f.ilike(a),
    "[not_ilike]": lambda f, a: ~f.ilike(a),
    "[in]": lambda f, a: f.in_(a),
    "[not_in]": lambda f, a: ~f.in_(a),
    "[any]": lambda f, a: f.any(a),
    "[not_any]": lambda f, a: func.not_(f.any(a)),
}

DEFAULT_BRACKET_OPERATOR: str = "[eq]"


class Environment(str, Enum):
    DEV = "DEV"
    TEST = "TEST"
    PROD = "PROD"

    @property
    def is_debug(self):
        return self in (self.DEV, self.TEST)

    @property
    def is_testing(self):
        return self == self.TEST

    @property
    def is_deployed(self) -> bool:
        return self in (self.PROD)
