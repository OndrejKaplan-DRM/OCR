"""Průběh rozpoznávání v okně: karta s kolečkem (busy.py), živé čtecí rámečky (viz.py) a přehrání průchodu ze záznamu."""
from __future__ import annotations

import os

from PySide6.QtCore import QObject

from .. import config
from .busy import BusyCard
from .viz import Viz


class Live(QObject):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.card = BusyCard(win.out)
        self.viz = Viz(win.src, win.out)
        self.viz.phase.connect(self._phase)
        win.runner.event.connect(self._event)

    def start(self, path: str) -> None:
        self.viz.stop()
        self.card.start(os.path.basename(path))

    def _event(self, ev: dict) -> None:
        if ev.get("krok") == "nacteno":
            self.win.set_file_label(ev.get("soubor", ""), ev.get("stran", 0), ev.get("velikost", 0))
        self.viz.handle(ev)

    def _phase(self, text: str, detail: str, frac) -> None:
        self.card.set(text, detail, frac)
        self.win.msg.setText(text + (" – " + detail if detail else ""))

    def finish(self) -> None:
        self.card.stop()
        self.viz.stop()

    def can_replay(self) -> bool:
        return bool(self.win.runner.events) and not self.win.runner.running()

    def replay(self, page: int, done, slow: bool = False) -> None:
        """Průchod stránky `page` (od 0) znovu ze záznamu: F6 skutečnou rychlostí (ui.replay_speed, 1×),
        Shift+F6 zpomaleně (ui.replay_slow, 0,35×)."""
        evs = [e for e in self.win.runner.events if e.get("strana") == page + 1]
        if not evs:
            return
        speed = config.get("ui.replay_slow" if slow else "ui.replay_speed")
        self.card.start(f"Přehrání průchodu ({speed:g}×) – {os.path.basename(self.win.path)}")

        def end():
            self.card.stop()
            done()
        self.viz.replay(evs, speed, end)

    def stop_replay(self) -> None:
        if self.viz.replaying:
            self.viz.stop()
            self.card.stop()
