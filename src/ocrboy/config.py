"""Nastavení: jediný zdroj pravdy je SCHEMA (výchozí hodnota, typ, meze, popis). Ukládá se do nastaveni/nastaveni.json
ve složce programu (přenosnost); neznámé a poškozené hodnoty se tiše vrátí na výchozí."""
from __future__ import annotations

import json
import os

from . import paths

SCHEMA: dict[str, tuple] = {
    # klíč: (výchozí, typ, min, max, popis)
    "ui.font_pt": (9, int, 7, 14, "velikost písma okna"),
    "ui.split": (0.5, float, 0.2, 0.8, "dělení plochy zdroj / výstup"),
    "ui.panel": ("kontrola", str, None, None, "otevřený boční panel (prázdné = žádný)"),
    "ui.counts": (True, bool, None, None, "ukazovat počty znaků na řádku"),
    "ui.show_voted": (False, bool, None, None, "zeleně ukazovat znaky rozhodnuté hlasováním"),
    "ui.sync": (True, bool, None, None, "zdroj a výstup se posouvají a zvětšují spolu"),
    "ui.loupe": (False, bool, None, None, "lupa na stejném místě zdroje i výstupu"),
    "ui.loupe_mag": (2.5, float, 1.5, 6.0, "zvětšení lupy"),
    "ui.rulers": (False, bool, None, None, "pravítka v milimetrech na obou plochách"),
    "ui.grid": (False, bool, None, None, "mřížka po 10 mm na obou plochách"),
    "ui.guides": (False, bool, None, None, "vodítka: zarovnání, účaří, bloky, nitkový kříž pod myší"),
    "ui.live": (True, bool, None, None, "průchod rozpoznáváním naživo (čtecí rámečky motorů)"),
    "ui.replay_speed": (1.0, float, 0.1, 2.0, "rychlost přehrání průchodu F6 (1 = skutečná; Ondřej 2026-12-09)"),
    "ui.replay_slow": (0.35, float, 0.05, 1.0, "rychlost zpomaleného přehrání Shift+F6"),
    "export.mark": (True, bool, None, None, "ve Wordu a Excelu podbarvit nejistá slova žlutě"),
    "recent": ([], list, None, None, "naposledy otevřené soubory"),
}
_values: dict = {}
_loaded = False


def _path() -> str:
    return os.path.join(paths.config_dir(), "nastaveni.json")


def _valid(key: str, v):
    default, typ, lo, hi, _d = SCHEMA[key]
    if typ is float and isinstance(v, int) and not isinstance(v, bool):
        v = float(v)
    if not isinstance(v, typ) or (typ is int and isinstance(v, bool)):
        return default
    if lo is not None and v < lo or hi is not None and v > hi:
        return default
    return v


def load() -> None:
    global _loaded
    _loaded = True
    try:
        with open(_path(), encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        raw = {}
    for k in SCHEMA:
        _values[k] = _valid(k, raw.get(k, SCHEMA[k][0]))


def get(key: str):
    if not _loaded:
        load()
    return _values.get(key, SCHEMA[key][0])


def set(key: str, value) -> None:  # noqa: A001 - stejné jméno jako v PDF-boy
    if not _loaded:
        load()
    _values[key] = _valid(key, value)
    save()


def save() -> None:
    tmp = _path() + ".part"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_values, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _path())
    except OSError:
        pass                                   # složka jen pro čtení (CD, síťový disk): nastavení se prostě neuloží


def add_recent(path: str) -> None:
    r = [p for p in get("recent") if p != path]
    set("recent", [path] + r[:11])
