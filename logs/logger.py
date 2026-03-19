import logging
import logging.config
import os

from src.constants import ROOT_PATH
from src.settings import settings

LOGGING_FILE: str = (
    "config/logging.prod.ini" if settings.API_ENV.is_deployed else "config/logging.ini"
)
logging.config.fileConfig(
    fname=os.path.join(ROOT_PATH, LOGGING_FILE), disable_existing_loggers=False
)


def get_logger(name, log_level=logging.INFO):
    logger = logging.getLogger(name)
    logger.setLevel(log_level)

    return logger
