import logging

import pytest

from app.logging_setup import HANDLER_NAME, configure_logging


@pytest.fixture(autouse=True)
def isolate_app_logger():
    logger = logging.getLogger("app")

    saved_handlers = logger.handlers.copy()
    saved_levels = logger.level

    logger.handlers.clear()
    logger.setLevel(logging.NOTSET)

    yield

    logger.handlers = saved_handlers
    logger.level = saved_levels


def test_repeated_calls_attach_one_handler():
    configure_logging()
    configure_logging()

    logger = logging.getLogger("app")
    handler = [handler for handler in logger.handlers if handler.name == HANDLER_NAME]

    assert len(handler) == 1
