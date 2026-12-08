"""Barvy na jednom místě (moderní vzhled PDF-boy). Žlutá, oranžová a červená mají v okně význam: nejisté slovo, znak
viděl jen jeden motor, řádek s nesouhlasným počtem znaků. Akcentní barva je jen inkoustová modrá."""
from __future__ import annotations

c = {
    "chrome": "#F4F5F7", "desk": "#E3E6EB", "paper": "#FFFFFF", "ink": "#1E2329", "ink2": "#56606D", "ink3": "#9AA2AD",
    "line": "#D4D8DE", "hover": "#E6E9EE", "press": "#D9DDE4", "accent": "#2459C0", "accent_soft": "#DBE5F8",
    "marker": "#FFD740", "page_edge": "#C2C7CF", "tip": "#262B33",
    "unsure": "#FFE066",        # nejisté slovo (podklad)
    "one": "#FFB15C",           # znak viděl jen jeden motor
    "flag": "#E5484D",          # řádek: počet znaků z obrazu nesedí
    "voted": "#B9E3C6",         # rozhodnuto hlasováním (jen při zapnutém zobrazení)
    "fixed": "#9CC3FF",         # opraveno ručně
    "link": "#2459C0",
    "ok": "#2E9E5B",            # kontrola sedí (počet znaků vlevo = vpravo, součet, kontrolní číslice)          # protějšek slova pod myší
    "work": "#ECEEF1",          # plocha výstupu („pracovní kopie“): lehce šedá, ať je jasné, že to není originál
}
name = "modern"


def modern() -> bool:
    return True
