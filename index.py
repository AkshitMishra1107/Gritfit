"""Vercel ASGI entry point; local runs continue to use ``run.py``."""
import os

if os.environ.get("VERCEL") == "1" and not os.environ.get("GRITFIT_DB"):
    # Vercel's function filesystem is read-only except for /tmp. This path is
    # writable for a preview but is not durable across cold starts/deployments.
    os.environ["GRITFIT_DB"] = "/tmp/gritfit.sqlite"

# Configure storage before importing the module, which constructs the app once.
from backend.app import app  # noqa: E402,F401
