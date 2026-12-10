import logging

import pytest

from app.logging_setup import HANDLER_NAME, configure_logging
from app.main import create_app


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


def test_create_app_configures_logging_before_the_version_lookup(monkeypatch, capsys):
    def fake_get_version():
        logging.getLogger("app.version").warning("test warning")
        return "0.0.0"

    monkeypatch.setattr("app.main.get_version", fake_get_version)

    create_app()

    captured = capsys.readouterr()
    assert "app.version" in captured.err
    assert "WARNING" in captured.err
