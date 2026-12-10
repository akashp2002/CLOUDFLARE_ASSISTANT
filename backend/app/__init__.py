"""FastAPI service. The ASGI app lives in app.main.

`uvicorn app:app` still works (it resolves to app.main.app), so start commands
from before the package layout keep working.
"""


def __getattr__(name):
    if name == "app":
        from app.main import app

        return app
    raise AttributeError(f"module 'app' has no attribute {name!r}")
