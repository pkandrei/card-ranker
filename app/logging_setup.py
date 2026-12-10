import logging

HANDLER_NAME = "card-ranker-stderr"
LOG_LEVEL = logging.WARNING


def configure_logging():
    logger = logging.getLogger("app")

    for handler in logger.handlers:
        if handler.name == HANDLER_NAME:
            return

    handler = logging.StreamHandler()
    handler.set_name(HANDLER_NAME)
    handler.setFormatter(logging.Formatter("%(name)s - %(levelname)s - %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(LOG_LEVEL)


# Give it a format: logging.Formatter(...) takes a format string, and setFormatter attaches it to the handler.
# The docs page "LogRecord attributes" lists the placeholders. You need the ones for the level name, the logger name and the message, in that order.


# Attach it and set the level: addHandler on the logger, and setLevel on the logger with your constant.
# The standard library has a ready-made constant for the warning level in the logging module.
