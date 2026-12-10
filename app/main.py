from fastapi import FastAPI

from app.logging_setup import configure_logging
from app.settings import get_settings
from app.version import get_version


def create_app():
    # Logging must be set up before get_version() runs: it logs a warning when
    # this module is imported if pyproject.toml cannot be read.
    configure_logging()

    title = get_settings().app_name
    version = get_version()
    app = FastAPI(title=title, version=version)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
