"""Rozvržení stránky z přečtených řádků a linek: tabulky (s linkami i bez), sloupce, odstavce, nadpisy, razítka, podpisy.

Cíl je struktura, ne poloha (zadání: „redukcionistický obraz“): odstavec je jeden blok s textem bez tvrdých zalomení,
tabulka má řádky a sloupce, razítko a podpis jsou obrázky. Kontroly smyslu: tabulka musí mít ≥ 2 řádky a ≥ 2 sloupce
a aspoň polovinu buněk s textem, jinak je to jen rámeček nebo linka mezi odstavci."""
from __future__ import annotations

import statistics

from . import model as M


def _overlap_y(a, b) -> float:
    return max(0, min(a[3], b[3]) - max(a[1], b[1])) / max(1, min(a[3] - a[1], b[3] - b[1]))


def _cluster(vals: list[float], tol: float) -> list[float]:
    out: list[list[float]] = []
    for v in sorted(vals):
        if out and v - out[-1][-1] <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(g) / len(g) for g in out]


# --- tabulky s linkami -----------------------------------------------------------------------------------------------
def ruled_tables(hs, vs, lh: float) -> list[dict]:
    """Mřížky z linek: skupina vodorovných a svislých linek, které se kříží. → [{box, ys, xs, hs, vs}]"""
    groups: list[dict] = []
    for h in hs:
        crossing = [v for v in vs if v[0] - 8 <= h[2] and v[2] + 8 >= h[0] and v[1] - 8 <= h[3] and v[3] + 8 >= h[1]]
        g = next((g for g in groups if any(v in g["vs"] for v in crossing)), None)
        if g is None:
            g = {"hs": [], "vs": []}
            groups.append(g)
        g["hs"].append(h)
        for v in crossing:
            if v not in g["vs"]:
                g["vs"].append(v)
    # sloučit skupiny se společnou svislou linkou
    merged: list[dict] = []
    for g in groups:
        tgt = next((m for m in merged if set(map(tuple, m["vs"])) & set(map(tuple, g["vs"]))), None)
        if tgt:
            tgt["hs"] += g["hs"]
            tgt["vs"] += [v for v in g["vs"] if v not in tgt["vs"]]
        else:
            merged.append(g)
    out = []
    for g in merged:
        if len(g["hs"]) < 2 or len(g["vs"]) < 2:
            continue
        ys = _cluster([(h[1] + h[3]) / 2 for h in g["hs"]], lh * 0.3)
        xs = _cluster([(v[0] + v[2]) / 2 for v in g["vs"]], lh * 0.3)
        if len(ys) < 2 or len(xs) < 2:
            continue
        out.append({"box": (int(xs[0]), int(ys[0]), int(xs[-1]), int(ys[-1])), "ys": ys, "xs": xs, "hs": g["hs"], "vs": g["vs"]})
    return out


def _has_v(vs, x: float, y0: float, y1: float, tol: float) -> bool:
    cov = sum(max(0, min(v[3], y1) - max(v[1], y0)) for v in vs if abs((v[0] + v[2]) / 2 - x) <= tol)
    return cov >= 0.6 * (y1 - y0)


def _has_h(hs, y: float, x0: float, x1: float, tol: float) -> bool:
    cov = sum(max(0, min(h[2], x1) - max(h[0], x0)) for h in hs if abs((h[1] + h[3]) / 2 - y) <= tol)
    return cov >= 0.6 * (x1 - x0)


def grid_cells(t: dict, lh: float) -> list[M.Cell]:
    """Buňky mřížky se sloučením tam, kde chybí dělicí linka."""
    ys, xs, tol = t["ys"], t["xs"], lh * 0.4
    R, C = len(ys) - 1, len(xs) - 1
    owner = [[(r, c) for c in range(C)] for r in range(R)]
    for r in range(R):
        for c in range(1, C):
            if not _has_v(t["vs"], xs[c], ys[r], ys[r + 1], tol):
                owner[r][c] = owner[r][c - 1]
    for r in range(1, R):
        for c in range(C):
            if owner[r][c] == (r, c) and not _has_h(t["hs"], ys[r], xs[c], xs[c + 1], tol) and owner[r - 1][c][1] == c:
                o = owner[r - 1][c]
                k = c
                while k < C and owner[r][k] == (r, c):
                    owner[r][k] = o
                    k += 1
    cells: dict[tuple[int, int], M.Cell] = {}
    for r in range(R):
        for c in range(C):
            o = owner[r][c]
            if o not in cells:
                cells[o] = M.Cell(o[0], o[1], (int(xs[c]), int(ys[r]), int(xs[c + 1]), int(ys[r + 1])))
            cell = cells[o]
            cell.rs = max(cell.rs, r - o[0] + 1)
            cell.cs = max(cell.cs, c - o[1] + 1)
            x0, y0, x1, y1 = cell.box
            cell.box = (min(x0, int(xs[c])), min(y0, int(ys[r])), max(x1, int(xs[c + 1])), max(y1, int(ys[r + 1])))
    return list(cells.values())


def _assign_words(lines: list[M.Line], cells: list[M.Cell]) -> list[M.Line]:
    """Slova řádků do buněk podle středu; vrátí řádky, které do tabulky nepatří."""
    rest = []
    for ln in lines:
        left = []
        for w in ln.words:
            cx, cy = (w.box[0] + w.box[2]) / 2, (w.box[1] + w.box[3]) / 2
            cell = next((c for c in cells if c.box[0] <= cx <= c.box[2] and c.box[1] <= cy <= c.box[3]), None)
            if cell is None:
                left.append(w)
                continue
            tgt = next((x for x in cell.lines if _overlap_y(x.box, w.box) > 0.5), None)
            if tgt is None:
                tgt = M.Line(w.box, [], list(ln.flags), size=ln.size)
                cell.lines.append(tgt)
            tgt.words.append(w)
            tgt.box = (min(tgt.box[0], w.box[0]), min(tgt.box[1], w.box[1]), max(tgt.box[2], w.box[2]), max(tgt.box[3], w.box[3]))
        if left:
            rest.append(M.Line(ln.box, left, ln.flags, ln.ink, ln.size) if len(left) < len(ln.words) else ln)
    for c in cells:
        c.lines.sort(key=lambda x: x.box[1])
        for x in c.lines:
            x.words.sort(key=lambda w: w.box[0])
    return rest


# --- řádky stránky ---------------------------------------------------------------------------------------------------
def rows_of(lines: list[M.Line]) -> list[list[M.Line]]:
    """Kusy řádků (detektor dělí řádek v širokých mezerách) → vizuální řádky zleva doprava."""
    rows: list[list[M.Line]] = []
    for ln in sorted(lines, key=lambda x: ((x.box[1] + x.box[3]) / 2, x.box[0])):
        tgt = next((r for r in rows[-3:] if any(_overlap_y(ln.box, x.box) > 0.5 for x in r)), None)
        if tgt is None:
            rows.append([ln])
        else:
            tgt.append(ln)
    for r in rows:
        r.sort(key=lambda x: x.box[0])
    return rows


def unruled_tables(rows: list[list[M.Line]], lh: float, width: int) -> list[tuple[int, int, list[float]]]:
    """Tabulka bez linek: ≥ 3 po sobě jdoucí řádky z ≥ 3 kusů (nebo ≥ 2 kusů s čísly), s mezerami ve stejných místech.
    → [(první řádek, poslední řádek, hranice sloupců)]"""
    def cand(r):
        if len(r) >= 3:
            return True
        return len(r) == 2 and any(ch.isdigit() for ln in r for ch in ln.text) and r[1].box[0] - r[0].box[2] > 3 * lh
    out = []
    i = 0
    while i < len(rows):
        j = i
        while j < len(rows) and cand(rows[j]) and (j == i or rows[j][0].box[1] - rows[j - 1][0].box[3] < 2.5 * lh):
            j += 1
        if j - i >= 3:
            seps = _column_gaps(rows[i:j], lh, width)
            if len(seps) >= 1:
                out.append((i, j - 1, seps))
            i = j
        else:
            i += 1
    return out


def _column_gaps(rows, lh: float, width: int) -> list[float]:
    cover = [0] * (width + 1)
    for r in rows:
        for ln in r:
            for w in ln.words:
                for x in range(max(0, w.box[0]), min(width, w.box[2])):
                    cover[x] += 1
    x0 = min(ln.box[0] for r in rows for ln in r)
    x1 = max(ln.box[2] for r in rows for ln in r)
    gaps, start = [], None
    need = max(1, len(rows) // 6)              # do mezery smí zasáhnout pár řádků (přesahující název položky)
    for x in range(x0, x1 + 1):
        empty = cover[x] < need
        if empty and start is None:
            start = x
        if not empty and start is not None:
            if x - start >= 0.9 * lh:
                gaps.append((start + x) / 2)
            start = None
    return gaps


def _table_from_gaps(rows, seps: list[float]) -> M.Block:
    xs = [min(ln.box[0] for r in rows for ln in r)] + seps + [max(ln.box[2] for r in rows for ln in r)]
    cells = []
    for ri, r in enumerate(rows):
        y0, y1 = min(ln.box[1] for ln in r), max(ln.box[3] for ln in r)
        for ci in range(len(xs) - 1):
            cells.append(M.Cell(ri, ci, (int(xs[ci]), int(y0), int(xs[ci + 1]), int(y1))))
    lines = [ln for r in rows for ln in r]
    _assign_words(lines, cells)
    box = (int(xs[0]), min(c.box[1] for c in cells), int(xs[-1]), max(c.box[3] for c in cells))
    return M.Block("table", box, cells=cells, rows=len(rows), cols=len(xs) - 1, ruled=False)


# --- sloupce a odstavce -------------------------------------------------------------------------------------------
def _gutter(rows, lh: float, width: int) -> float | None:
    """Svislá mezera mezi dvěma sloupci textu: prázdný pruh, kterým prochází ≥ 6 řádků z obou stran."""
    multi = [r for r in rows if len(r) == 2 and r[1].box[0] - r[0].box[2] > 1.2 * lh]
    if len(multi) < 6:
        return None
    gaps = [(r[0].box[2] + r[1].box[0]) / 2 for r in multi]
    g = statistics.median(gaps)
    near = [x for x in gaps if abs(x - g) < 2 * lh]
    return g if len(near) >= 0.7 * len(multi) else None


def paragraphs(lines: list[M.Line], lh: float, col: int, x0: float, x1: float, dpi: float) -> list[M.Block]:
    """Řádky jednoho sloupce (shora dolů) → odstavce a nadpisy."""
    if not lines:
        return []
    heights = [ln.box[3] - ln.box[1] for ln in lines]
    med_h = statistics.median(heights)
    sizes = [ln.size for ln in lines if ln.size]
    body = statistics.median(sizes) if sizes else 0.0
    gaps = [lines[i + 1].box[1] - lines[i].box[3] for i in range(len(lines) - 1)]
    near = [g for g in gaps if g < 0.9 * med_h]         # mezery uvnitř odstavců (ne mezi bloky)
    med_gap = statistics.median(near) if len(near) >= 3 else med_h * 0.35
    cw = med_h * 0.45
    blocks: list[M.Block] = []
    cur: list[M.Line] = []

    def flush():
        if not cur:
            return
        box = (min(ln.box[0] for ln in cur), min(ln.box[1] for ln in cur), max(ln.box[2] for ln in cur),
               max(ln.box[3] for ln in cur))
        size = statistics.median([ln.size for ln in cur if ln.size] or [body])
        heading = len(cur) <= 2 and body > 0 and size > 1.15 * body
        bold = sum(1 for ln in cur for w in ln.words if w.bold) > 0.6 * sum(len(ln.words) for ln in cur)
        heading = heading or (bold and len(cur) == 1 and len(cur[0].text) < 80)
        b = M.Block("heading" if heading else "para", box, list(cur), column=col)
        b.align = _align(cur, x0, x1, cw)
        b.indent = round(max(0.0, cur[0].box[0] - min(ln.box[0] for ln in cur)) / dpi * 72, 1) if len(cur) > 1 else 0.0
        b.left = round((box[0] - x0) / dpi * 72, 1)
        b.breaks = len(cur) > 1 and all(ln.box[2] - ln.box[0] < 0.6 * (x1 - x0) for ln in cur[:-1]) \
            and not any(ln.text.endswith("-") for ln in cur)
        blocks.append(b)
        cur.clear()

    for i, ln in enumerate(lines):
        if cur:
            prev = cur[-1]
            gap = ln.box[1] - prev.box[3]
            size_jump = (len(ln.text) >= 12 and len(prev.text) >= 12 and bool(ln.size and prev.size)
                         and abs(ln.size - prev.size) > 0.15 * max(ln.size, prev.size))
            indented = ln.box[0] - min(x.box[0] for x in cur) > 1.5 * cw and len(cur) >= 1
            short_prev = prev.box[2] < x1 - 6 * cw and prev.text.rstrip()[-1:] in ".:!?“\""
            if gap > max(med_gap * 1.6, med_gap + 0.35 * med_h) or size_jump or indented or (short_prev and gap > med_gap * 1.2):
                flush()
        cur.append(ln)
    flush()
    return blocks


def _align(lines: list[M.Line], x0: float, x1: float, cw: float) -> str:
    lefts = [ln.box[0] for ln in lines]
    rights = [ln.box[2] for ln in lines]
    if len(lines) == 1:
        mid = (lines[0].box[0] + lines[0].box[2]) / 2
        if abs(mid - (x0 + x1) / 2) < 2 * cw and lines[0].box[0] - x0 > 6 * cw:
            return "center"
        if x1 - lines[0].box[2] < 2 * cw and lines[0].box[0] - x0 > 10 * cw:
            return "right"
        return "left"
    body = lines[:-1]
    l_even = max(ln.box[0] for ln in body[1:] or body) - min(ln.box[0] for ln in body[1:] or body) < 1.5 * cw
    r_even = max(ln.box[2] for ln in body) - min(ln.box[2] for ln in body) < 1.2 * cw
    mids = [(a + b) / 2 for a, b in zip(lefts, rights)]
    if not l_even and max(mids) - min(mids) < 2 * cw:
        return "center"
    if r_even and l_even:
        return "justify"
    if r_even and not l_even:
        return "right"
    return "left"


def build(page: M.Page, hs, vs, marks) -> list[M.Block]:
    lines = page.lines
    if not lines:
        return [M.Block("image", m.box, role=m.role) for m in marks]
    lh = statistics.median([ln.box[3] - ln.box[1] for ln in lines])
    blocks: list[M.Block] = []
    # 1) tabulky s linkami (s kontrolou smyslu)
    used_h: set = set()
    for t in ruled_tables(hs, vs, lh):
        cells = grid_cells(t, lh)
        inside = [ln for ln in lines if t["box"][0] - 5 <= (ln.box[0] + ln.box[2]) / 2 <= t["box"][2] + 5
                  and t["box"][1] - 5 <= (ln.box[1] + ln.box[3]) / 2 <= t["box"][3] + 5]
        rest = _assign_words(inside, cells)
        filled = sum(1 for c in cells if c.lines)
        R, C = len(t["ys"]) - 1, len(t["xs"]) - 1
        if R >= 1 and C >= 2 and filled >= 0.4 * len(cells) or (R >= 2 and C >= 1 and filled >= 0.5 * len(cells) and C > 1):
            blocks.append(M.Block("table", t["box"], cells=cells, rows=R, cols=C, ruled=True))
            lines = [ln for ln in lines if ln not in inside] + rest
            used_h.update(map(tuple, t["hs"]))
        else:
            for c in cells:                      # rámeček, ne tabulka: řádky zpět
                c.lines.clear()
    # 2) tabulky bez linek
    rows = rows_of(lines)
    taken: set[int] = set()
    for i, j, seps in unruled_tables(rows, lh, page.width):
        blocks.append(_table_from_gaps(rows[i:j + 1], seps))
        taken.update(range(i, j + 1))
    rows = [r for k, r in enumerate(rows) if k not in taken]
    # 3) sloupce: řádky se dvěma kusy přes mezeru uprostřed
    g = _gutter(rows, lh, page.width)
    singles: list[M.Line] = []
    for r in rows:                               # kusy řádku (detektor dělí v širokých mezerách) → jeden řádek; přes mezeru
        groups = [r] if g is None else [[x for x in r if x.box[2] <= g], [x for x in r if x.box[0] >= g],
                                        [x for x in r if x.box[0] < g < x.box[2]]]   # mezi sloupci ne
        for grp in groups:
            if len(grp) > 1:
                singles.append(_join_row(grp))
            elif grp:
                singles.append(grp[0])
    region = None
    xs0 = min(ln.box[0] for ln in singles) if singles else 0
    xs1 = max(ln.box[2] for ln in singles) if singles else page.width
    if g is not None:
        two = [r for r in rows if len(r) == 2 and r[0].box[2] < g < r[1].box[0]]
        top = min(r[0].box[1] for r in two)
        bottom = max(max(x.box[3] for x in r) for r in two)
        region = (top, bottom, g)
        above = sorted((ln for ln in singles if ln.box[3] <= top + 2), key=lambda x: x.box[1])
        below = sorted((ln for ln in singles if ln.box[1] >= bottom - 2 and ln.box[0] < g < ln.box[2]), key=lambda x: x.box[1])
        mid = [ln for ln in singles if ln not in above and ln not in below]
        left = sorted((ln for ln in mid if (ln.box[0] + ln.box[2]) / 2 < g), key=lambda x: x.box[1])
        right = sorted((ln for ln in mid if (ln.box[0] + ln.box[2]) / 2 >= g), key=lambda x: x.box[1])
        blocks += paragraphs(above, lh, 0, xs0, xs1, page.dpi)
        blocks += paragraphs(left, lh, 1, xs0, g, page.dpi)
        blocks += paragraphs(right, lh, 2, g, xs1, page.dpi)
        blocks += paragraphs(below, lh, 0, xs0, xs1, page.dpi)
    else:
        blocks += paragraphs(sorted(singles, key=lambda x: x.box[1]), lh, 0, xs0, xs1, page.dpi)
    # 4) razítka, podpisy, volné linky
    blocks += [M.Block("image", m.box, role=m.role) for m in marks]
    for h in hs:
        if tuple(h) not in used_h and not any(b.kind == "table" and b.box[1] - 5 <= h[1] <= b.box[3] + 5 for b in blocks):
            blocks.append(M.Block("rule", tuple(h)))
    blocks.sort(key=lambda b: _reading_key(b, region))
    page.lines = [ln for b in blocks for ln in (b.lines if b.kind != "table" else [x for c in sorted(b.cells, key=lambda c: (c.r, c.c)) for x in c.lines])]
    return blocks


def _reading_key(b: M.Block, region):
    """Pořadí čtení: nad sloupci, levý sloupec, pravý sloupec, pod sloupci; jinak shora dolů."""
    if region is None:
        return (0, 0, b.box[1], b.box[0])
    top, bottom, g = region
    cy = (b.box[1] + b.box[3]) / 2
    if b.column == 0 and not (top <= cy <= bottom and b.box[2] - b.box[0] < 0.6 * 2 * g):
        return (0 if cy < top else 2, 0, b.box[1], b.box[0])
    col = b.column or (1 if (b.box[0] + b.box[2]) / 2 < g else 2)
    return (1, col, b.box[1], b.box[0])


def _join_row(r: list[M.Line]) -> M.Line:
    words = [w for ln in r for w in ln.words]
    box = (min(ln.box[0] for ln in r), min(ln.box[1] for ln in r), max(ln.box[2] for ln in r), max(ln.box[3] for ln in r))
    flags = sorted({f for ln in r for f in ln.flags})
    out = M.Line(box, words, flags, sum(ln.ink for ln in r), max(ln.size for ln in r))
    out.tabs = [k for k in range(1, len(r))]          # type: ignore[attr-defined]
    return out
