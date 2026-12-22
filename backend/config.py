"""Runtime cost policy. The normal app never uses a paid provider."""
import os


def free_only(config=None):
    settings = os.environ if config is None else config
    return str(settings.get("GRITFIT_FREE_ONLY", "true")).strip().lower() != "false"

