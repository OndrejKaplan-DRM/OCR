"""Cesty aplikace: složka programu (přenosná), modely, nastavení. Nic mimo složku programu se nezapisuje."""
from __future__ import annotations

import os
import sys


def app_dir() -> str:
    """Složka programu: u sestavené aplikace vedle .exe, při vývoji kořen repa."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def models_dir() -> str:
    return os.environ.get("OCRBOY_MODELS") or os.path.join(app_dir(), "models")


def tessdata() -> str:
    return os.path.join(models_dir(), "tessdata")


def tessdata_fast() -> str:
    return os.path.join(models_dir(), "tessdata_fast")


def paddle(name: str) -> str:
    return os.path.join(models_dir(), "paddle", name)


def config_dir() -> str:
    d = os.environ.get("OCRBOY_HOME") or os.path.join(app_dir(), "nastaveni")
    os.makedirs(d, exist_ok=True)
    return d
